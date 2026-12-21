from django.db import models
from apps.facilities.models import Facility


class MedicineCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Medicine categories"

    def __str__(self):
        return self.name


class Medicine(models.Model):
    name = models.CharField(max_length=180, db_index=True)
    generic_name = models.CharField(max_length=180, blank=True, db_index=True)
    brand_name = models.CharField(max_length=120, blank=True)
    category = models.ForeignKey(
        MedicineCategory,
        on_delete=models.PROTECT,
        related_name="medicines",
    )

    description = models.TextField(blank=True)
    strength = models.CharField(max_length=80, blank=True)
    dosage_form = models.CharField(max_length=80, blank=True)

    requires_prescription = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    image = models.ImageField(
        upload_to="medicines/",
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name", "is_active"]),
            models.Index(fields=["category", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} {self.strength}".strip()


class FacilityMedicine(models.Model):
    facility = models.ForeignKey(
        Facility,
        on_delete=models.CASCADE,
        related_name="medicine_listings",
    )
    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name="facility_listings",
    )

    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)

    is_available = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["medicine__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "medicine"],
                name="unique_facility_medicine",
            ),
        ]
        indexes = [
            models.Index(fields=["facility", "is_available"]),
            models.Index(fields=["medicine", "is_available"]),
        ]

    def __str__(self):
        return f"{self.medicine.name} at {self.facility.name}"

    @property
    def in_stock(self):
        return self.is_available and self.stock_quantity > 0
