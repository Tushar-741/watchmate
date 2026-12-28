from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountTests(APITestCase):
    def test_register_login_logout(self):
        payload = {"username": "reviewer", "email": "reviewer@example.com",
                   "password": "A-unique-long-password!48", "password2": "A-unique-long-password!48"}
        response = self.client.post("/account/register/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        token = response.data["token"]
        self.assertTrue(User.objects.get(username="reviewer").check_password(payload["password"]))
        self.assertNotIn("password", response.data)

        response = self.client.post("/account/login/", {"username": payload["username"], "password": payload["password"]})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["token"], token)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.client.post("/account/logout/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post("/account/logout/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_password_mismatch_rejected(self):
        response = self.client.post("/account/register/", {
            "username": "reviewer", "email": "reviewer@example.com",
            "password": "A-unique-long-password!48", "password2": "different",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username="reviewer").exists())
