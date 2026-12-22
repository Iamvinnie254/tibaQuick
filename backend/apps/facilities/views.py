from math import asin, cos, radians, sin, sqrt

from django.db.models import Q
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from api.pagination import StandardPageNumberPagination

from .models import Facility
from .serializers import FacilitySerializer


class FacilityListView(generics.ListAPIView):
    serializer_class = FacilitySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        queryset = Facility.objects.filter(is_active=True, is_verified=True)

        facility_type = self.request.query_params.get("type")
        county = self.request.query_params.get("county")
        town = self.request.query_params.get("town")
        search = self.request.query_params.get("search")
        verified = self.request.query_params.get("verified")

        if facility_type:
            queryset = queryset.filter(facility_type=facility_type.upper())

        if county:
            queryset = queryset.filter(county__icontains=county)

        if town:
            queryset = queryset.filter(town__icontains=town)

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(address__icontains=search)
                | Q(town__icontains=search)
                | Q(county__icontains=search)
            )

        if verified == "true":
            queryset = queryset.filter(is_verified=True)

        latitude = self.request.query_params.get("latitude")
        longitude = self.request.query_params.get("longitude")
        radius = self.request.query_params.get("radius_km")

        if latitude is not None or longitude is not None or radius is not None:
            if latitude is None or longitude is None:
                raise ValidationError(
                    "Both latitude and longitude are required for nearby search."
                )

            try:
                lat = float(latitude)
                lon = float(longitude)
                radius_km = float(radius or 20)
            except ValueError:
                raise ValidationError("Invalid location or radius.")

            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValidationError("Invalid latitude or longitude.")

            if not (0 < radius_km <= 200):
                raise ValidationError("radius_km must be between 0 and 200.")

            # Bounding-box prefilter avoids calculating distances for every row.
            lat_delta = radius_km / 111.0
            lon_delta = radius_km / max(1.0, 111.0 * cos(radians(lat)))

            queryset = queryset.filter(
                latitude__isnull=False,
                longitude__isnull=False,
                latitude__gte=lat - lat_delta,
                latitude__lte=lat + lat_delta,
                longitude__gte=lon - lon_delta,
                longitude__lte=lon + lon_delta,
            )

            nearby_ids = []

            for facility in queryset:
                facility_lat = float(facility.latitude)
                facility_lon = float(facility.longitude)

                dlat = radians(facility_lat - lat)
                dlon = radians(facility_lon - lon)

                a = (
                    sin(dlat / 2) ** 2
                    + cos(radians(lat))
                    * cos(radians(facility_lat))
                    * sin(dlon / 2) ** 2
                )

                distance = 6371 * 2 * asin(sqrt(a))

                if distance <= radius_km:
                    facility.distance_km = round(distance, 2)
                    nearby_ids.append(facility.pk)

            queryset = queryset.filter(pk__in=nearby_ids)

        return queryset


class FacilityDetailView(generics.RetrieveAPIView):
    serializer_class = FacilitySerializer
    permission_classes = [permissions.AllowAny]
    queryset = Facility.objects.filter(is_active=True, is_verified=True)
