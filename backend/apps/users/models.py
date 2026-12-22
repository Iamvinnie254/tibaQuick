from django.conf import settings
from django.db import models


class UserProfile(models.Model):

    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", "Customer"
        PHARMACY_ADMIN = "PHARMACY_ADMIN", "Pharmacy Administrator"
        PHARMACIST = "PHARMACIST", "Pharmacist"
        DELIVERY_AGENT = "DELIVERY_AGENT", "Delivery Agent"
        PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform Administrator"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    assigned_facilities = models.ManyToManyField(
        "facilities.Facility",
        blank=True,
        related_name="assigned_staff_profiles",
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
    )

    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
    )

    phone_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
