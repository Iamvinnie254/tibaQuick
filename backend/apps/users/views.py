from django.contrib.gis import serializers
from django.shortcuts import render

from django.contrib.auth import get_user_model
from django.db import IntegrityError

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile
from .serializers import (
    RegistrationSerializer,
    UserProfileSerializer,
)

from rest_framework import serializers

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = serializer.save()
        except IntegrityError:
            return Response(
                {"detail": ("An account with these details already exists.")},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "message": "Your account has been created successfully.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "role": user.profile.role,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class EmailOrUsernameTokenSerializer(TokenObtainPairSerializer):
    username_field = "username"

    def validate(self, attrs):
        identifier = attrs.get("username", "").strip()
        password = attrs.get("password")

        user = User.objects.filter(username__iexact=identifier).first()

        if user is None:
            user = User.objects.filter(email__iexact=identifier).first()

        if user is None:
            raise serializers.ValidationError(
                "No active account found with the supplied credentials."
            )

        attrs["username"] = user.get_username()
        attrs["password"] = password

        return super().validate(attrs)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = EmailOrUsernameTokenSerializer(
            data={
                "username": request.data.get("identifier", ""),
                "password": request.data.get("password", ""),
            },
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        return Response(serializer.validated_data)


class CurrentUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_profile(self, user):
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "role": (
                    UserProfile.Role.PLATFORM_ADMIN
                    if user.is_superuser
                    else UserProfile.Role.CUSTOMER
                )
            },
        )

        return profile

    def get(self, request):
        profile = self.get_profile(request.user)

        serializer = UserProfileSerializer(profile)

        return Response(serializer.data)

    def patch(self, request):
        profile = self.get_profile(request.user)

        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"detail": "A refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()

        except TokenError:
            return Response(
                {"detail": "The refresh token is invalid or expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Successfully logged out."},
            status=status.HTTP_200_OK,
        )
