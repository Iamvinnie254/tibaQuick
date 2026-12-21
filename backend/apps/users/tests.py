import uuid

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import UserProfile

User = get_user_model()


class RegistrationLoginFlowTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        suffix = uuid.uuid4().hex[:10]
        self.username = f"tester{suffix}"
        self.email = f"tester{suffix}@example.com"
        self.password = "StrongPass123!"
        self.registration_data = {
            "first_name": "Test",
            "last_name": "User",
            "username": self.username,
            "email": self.email,
            "phone_number": "",
            "password": self.password,
            "password_confirm": self.password,
        }

    def register(self):
        return self.client.post(
            reverse("register"),
            self.registration_data,
            format="json",
        )

    def login(self, identifier):
        return self.client.post(
            reverse("login"),
            {"identifier": identifier, "password": self.password},
            format="json",
        )

    def test_registration_creates_user_and_profile(self):
        response = self.register()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username=self.username)
        self.assertEqual(user.email, self.email)
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(user.profile.role, UserProfile.Role.CUSTOMER)

    def test_login_with_email_returns_tokens_for_current_user(self):
        self.register()

        response = self.login(self.email)

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )
        profile_response = self.client.get(reverse("current-user"))

        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data["email"], self.email)

    def test_login_with_username(self):
        self.register()

        response = self.login(self.username)

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

    def test_login_with_wrong_password_is_rejected(self):
        self.register()

        response = self.client.post(
            reverse("login"),
            {"identifier": self.email, "password": "WrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_duplicate_email_registration_is_rejected(self):
        self.assertEqual(self.register().status_code, status.HTTP_201_CREATED)

        response = self.client.post(
            reverse("register"),
            {
                **self.registration_data,
                "username": f"other{uuid.uuid4().hex[:10]}",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
