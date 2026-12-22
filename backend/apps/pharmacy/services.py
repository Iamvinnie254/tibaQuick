from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.catalog.models import FacilityMedicine

from .models import AuditLog, FacilityStaff, InventoryMovement, Notification


def audit(actor, action, object_type, object_id=None, facility=None, details=None):
    return AuditLog.objects.create(
        facility=facility,
        actor=actor,
        action=action,
        object_type=object_type,
        object_id=object_id,
        details=details or {},
    )


def notify(recipient, notification_type, title, message, facility=None, obj=None):
    return Notification.objects.create(
        recipient=recipient,
        facility=facility,
        notification_type=notification_type,
        title=title,
        message=message,
        related_object_type=obj.__class__.__name__ if obj else "",
        related_object_id=obj.pk if obj else None,
    )


def notify_facility_staff(facility, notification_type, title, message, obj=None, roles=None):
    memberships = FacilityStaff.objects.filter(facility=facility, is_active=True)
    if roles:
        memberships = memberships.filter(staff_role__in=roles)
    recipient_ids = set(memberships.values_list("user_id", flat=True))
    if facility.owner_id:
        recipient_ids.add(facility.owner_id)
    return [
        notify(user, notification_type, title, message, facility, obj)
        for user in get_user_model().objects.filter(pk__in=recipient_ids)
    ]


@transaction.atomic
def change_stock(
    *, listing_id, actor, movement_type, quantity, reason, reference="", target_quantity=None
):
    if quantity is None or quantity <= 0:
        raise ValidationError({"quantity": "Quantity must be a positive integer."})
    if not reason.strip():
        raise ValidationError({"reason": "A reason is required for every stock movement."})

    listing = FacilityMedicine.objects.select_for_update().select_related(
        "facility", "medicine"
    ).get(pk=listing_id)
    previous = listing.stock_quantity

    if target_quantity is not None:
        if target_quantity < 0:
            raise ValidationError({"stock_quantity": "Stock cannot become negative."})
        delta = target_quantity - previous
        if delta == 0:
            raise ValidationError({"stock_quantity": "The stock quantity is unchanged."})
        quantity = abs(delta)
        if movement_type != InventoryMovement.Type.STOCK_CORRECTION:
            movement_type = (
                InventoryMovement.Type.STOCK_ADJUSTMENT_INCREASE
                if delta > 0
                else InventoryMovement.Type.STOCK_ADJUSTMENT_DECREASE
            )
        new_quantity = target_quantity
    else:
        delta = quantity if movement_type in {
            InventoryMovement.Type.STOCK_RECEIVED,
            InventoryMovement.Type.STOCK_RETURNED,
            InventoryMovement.Type.STOCK_ADJUSTMENT_INCREASE,
        } else -quantity
        new_quantity = previous + delta
        if new_quantity < 0:
            raise ValidationError({"quantity": "Insufficient stock for this movement."})

    listing.stock_quantity = new_quantity
    listing.updated_by = actor
    if movement_type == InventoryMovement.Type.STOCK_RECEIVED:
        listing.last_restocked_at = timezone.now()
    if new_quantity > 0:
        listing.is_available = True
    elif movement_type in {
        InventoryMovement.Type.STOCK_SOLD,
        InventoryMovement.Type.STOCK_ADJUSTMENT_DECREASE,
        InventoryMovement.Type.STOCK_CORRECTION,
    }:
        listing.is_available = False
    update_fields = ["stock_quantity", "is_available", "updated_by", "updated_at"]
    if movement_type == InventoryMovement.Type.STOCK_RECEIVED:
        update_fields.append("last_restocked_at")
    listing.save(update_fields=update_fields)

    movement = InventoryMovement.objects.create(
        facility=listing.facility,
        listing=listing,
        movement_type=movement_type,
        quantity=quantity,
        previous_quantity=previous,
        new_quantity=new_quantity,
        reason=reason.strip(),
        reference=reference,
        performed_by=actor,
    )
    audit(
        actor,
        "inventory.stock_changed",
        "FacilityMedicine",
        listing.pk,
        listing.facility,
        {"movement_id": movement.pk, "previous": previous, "new": new_quantity},
    )
    if previous > listing.reorder_level and new_quantity <= listing.reorder_level:
        notify_facility_staff(
            listing.facility,
            "LOW_STOCK",
            "Inventory needs attention",
            f"{listing.medicine.name} is now {'out of stock' if new_quantity == 0 else 'at or below its reorder level'}.",
            listing,
            roles={FacilityStaff.Role.OWNER, FacilityStaff.Role.PHARMACY_MANAGER, FacilityStaff.Role.INVENTORY_CLERK},
        )
    return listing, movement


def operational_order_transition(order, actor, target_status, reason=""):
    from apps.orders.models import Order

    transitions = {
        Order.Status.PENDING: {Order.Status.ACCEPTED, Order.Status.REJECTED, Order.Status.CANCELLED},
        Order.Status.ACCEPTED: {Order.Status.PREPARING},
        Order.Status.PREPARING: {Order.Status.READY_FOR_DISPATCH},
        Order.Status.READY_FOR_DISPATCH: {Order.Status.OUT_FOR_DELIVERY},
        Order.Status.OUT_FOR_DELIVERY: {Order.Status.DELIVERED},
    }
    if target_status == Order.Status.CANCELLED and order.status not in {Order.Status.PENDING}:
        raise ValidationError({"status": "Only pending orders may be cancelled by pharmacy staff."})
    if target_status not in transitions.get(order.status, set()):
        raise ValidationError({"status": f"Cannot move an order from {order.status} to {target_status}."})
    if target_status == Order.Status.REJECTED and not reason.strip():
        raise ValidationError({"reason": "A rejection reason is required."})

    now = timezone.now()
    old_status = order.status
    order.status = target_status
    order.status_updated_by = actor
    update_fields = ["status", "status_updated_by", "updated_at"]
    if target_status == Order.Status.ACCEPTED:
        order.accepted_at = now
        update_fields.append("accepted_at")
    elif target_status == Order.Status.PREPARING:
        order.preparing_at = now
        update_fields.append("preparing_at")
    elif target_status == Order.Status.READY_FOR_DISPATCH:
        order.ready_for_dispatch_at = now
        update_fields.append("ready_for_dispatch_at")
    elif target_status == Order.Status.REJECTED:
        order.rejected_at = now
        order.rejected_by = actor
        order.rejection_reason = reason.strip()
        update_fields.extend(["rejected_at", "rejected_by", "rejection_reason"])
    order.save(update_fields=update_fields)

    if target_status in {Order.Status.REJECTED, Order.Status.CANCELLED}:
        for item in order.items.select_related("listing"):
            if not item.listing_id:
                continue
            change_stock(
                listing_id=item.listing_id,
                actor=actor,
                movement_type=InventoryMovement.Type.STOCK_RETURNED,
                quantity=item.quantity,
                reason=f"Order {target_status.lower()}: {reason or order.order_number}",
                reference=order.order_number,
            )

    audit(
        actor,
        "order.status_changed",
        "Order",
        order.pk,
        order.facility,
        {"from": old_status, "to": target_status, "reason": reason.strip()},
    )
    notify(order.user, f"ORDER_{target_status}", "Order update", f"Your order {order.order_number} is {target_status.lower().replace('_', ' ')}.", order.facility, order)
    return order
