from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Facility(models.Model):
    class FacilityType(models.TextChoices):
        PHARMACY = "PHARMACY", "Pharmacy"
        HOSPITAL = "HOSPITAL", "Hospital"
        CLINIC = "CLINIC", "Clinic"

    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)

    facility_type = models.CharField(
        max_length=20,
        choices=FacilityType.choices,
        db_index=True,
    )

    description = models.TextField(blank=True)
    license_number = models.CharField(max_length=100, blank=True)

    phone_number = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)

    address = models.CharField(max_length=255)
    town = models.CharField(max_length=100, db_index=True)
    county = models.CharField(max_length=100, db_index=True)

    latitude = models.DecimalField(
        max_digits=10, decimal_places=7, null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=10, decimal_places=7, null=True, blank=True
    )

    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)
    operating_hours = models.CharField(max_length=255, blank=True)
    # This is an operator-maintained status. It is deliberately independent
    # from the free-form operating-hours description.
    is_open = models.BooleanField(default=False, db_index=True)

    image = models.ImageField(
        upload_to="facilities/",
        null=True,
        blank=True,
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_facilities",
    )

    is_active = models.BooleanField(default=True, db_index=True)
    is_verified = models.BooleanField(default=False, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["facility_type", "is_active"]),
            models.Index(fields=["county", "town"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "facility"
            slug = base_slug
            counter = 1

            while Facility.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base_slug}-{counter}"

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_facility_type_display()})"
