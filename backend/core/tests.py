
import hashlib

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.models import Invitation, Membership, Workspace
from core.services.invitations import create_invitation
from rest_framework import status   

User = get_user_model()


class HealthCheckTests(SimpleTestCase):

    def test_health_check_returns_successful_json(self):
        response = self.client.get(reverse("health-check"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "Northstar-api",
            },
        )

    def test_health_check_rejects_post_requests(self):
        response = self.client.post(reverse("health-check"))

        self.assertEqual(response.status_code, 405)


class InvitationServiceTests(TestCase):

    # Set up the test environment and create a workspace and an owner user
    def setUp(self):
        """
        Create reusable test data before each test.
        """

        self.workspace = Workspace.objects.create(
            name="Test Business"
        )

        self.owner = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="TestPassword123!",
        )

        self.owner_membership = Membership.objects.create(
            user=self.owner,
            workspace=self.workspace,
            role=Membership.Role.OWNER,
        )

    # Test that an owner can successfully create an invitation
    def test_owner_can_create_invitation(self):

        invitation, raw_token = create_invitation(
            workspace=self.workspace,
            email="sarah@example.com",
            role=Invitation.Role.MEMBER,
            invited_by=self.owner,
        )

        self.assertEqual(invitation.email, "sarah@example.com")
        self.assertEqual(invitation.status, Invitation.Status.PENDING)

        self.assertNotEqual(invitation.token_hash, raw_token)

        expected_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        self.assertEqual(invitation.token_hash, expected_hash)

    # Test that email normalization works correctly (strip whitespace and convert to lowercase)
    def test_email_is_normalized(self):

        invitation, raw_token = create_invitation(
            workspace=self.workspace,
            email="  SARAH@EXAMPLE.COM  ",
            role=Invitation.Role.MEMBER,
            invited_by=self.owner,
        )

        self.assertEqual(
            invitation.email,
            "sarah@example.com",
        )

    # Test that an owner cannot create an invitation with an invalid role
    def test_owner_cannot_invite_with_invalid_role(self):

        with self.assertRaises(ValidationError):

            create_invitation(
                workspace=self.workspace,
                email="sarah@example.com",
                role="owner",
                invited_by=self.owner,
            )

    # Test that an ordinary member cannot send invitations
    def test_ordinary_member_cannot_send_invitation(self):

        member = User.objects.create_user(
            username="member@example.com",
            email="member@example.com",
            password="TestPassword123!",
        )

        Membership.objects.create(
            user=member,
            workspace=self.workspace,
            role=Membership.Role.MEMBER,
        )

        with self.assertRaises(ValidationError):

            create_invitation(
                workspace=self.workspace,
                email="sarah@example.com",
                role=Invitation.Role.MEMBER,
                invited_by=member,
            )

    # Test that an inactive owner cannot send invitations
    def test_inactive_owner_cannot_send_invitation(self):

        self.owner_membership.is_active = False
        self.owner_membership.save()

        with self.assertRaises(ValidationError):

            create_invitation(
                workspace=self.workspace,
                email="sarah@example.com",
                role=Invitation.Role.MEMBER,
                invited_by=self.owner,
            )


    # Test that duplicate pending invitations are rejected
    def test_duplicate_pending_invitation_is_rejected(self):

        create_invitation(
            workspace=self.workspace,
            email="sarah@example.com",
            role=Invitation.Role.MEMBER,
            invited_by=self.owner,
        )

        with self.assertRaises(ValidationError):

            create_invitation(
                workspace=self.workspace,
                email="sarah@example.com",
                role=Invitation.Role.MEMBER,
                invited_by=self.owner,
            )


class BusinessOwnerRegistrationTests(TestCase):

    # Set up the test environment and define the registration URL and data
    def setUp(self):
        self.registration_url = reverse("register-business-owner")

        self.registration_data = {
            "first_name": "Sarah",
            "last_name": "Johnson",
            "email": "sarah@example.com",
            "password": "StrongPassword!2026",
            "business_name": "Sarah Consulting",
        }

    # Test that a business owner can register successfully and create a workspace
    def test_business_owner_can_register_successfully(self):
        response = self.client.post(
            self.registration_url,
            self.registration_data,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(email="sarah@example.com")
        workspace = Workspace.objects.get(name="Sarah Consulting")

        membership = Membership.objects.get(
            user=user,
            workspace=workspace,
        )

        self.assertEqual(membership.role, Membership.Role.OWNER)
        self.assertTrue(user.check_password("StrongPassword!2026"))

        self.assertNotIn("password", response.json()["user"])

    # Test that duplicate email registrations are rejected
    def test_duplicate_email_registration_is_rejected(self):
        User.objects.create_user(
            username="sarah@example.com",
            email="sarah@example.com",
            password="StrongPassword!2026",
        )

        response = self.client.post(
            self.registration_url,
            self.registration_data,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(User.objects.filter(email="sarah@example.com").count(), 1)

        self.assertFalse(
            Workspace.objects.filter(name="Sarah Consulting").exists()
        )

    # Test that invalid email formats are rejected during registration
    def test_invalid_registration_does_not_create_records(self):
        invalid_data = self.registration_data.copy()
        invalid_data["email"] = "not-an-email"

        response = self.client.post(
            self.registration_url,
            invalid_data,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(
            User.objects.filter(email="not-an-email").exists()
        )

        self.assertFalse(
            Workspace.objects.filter(name="Sarah Consulting").exists()
        ) 

    # Test that weak passwords are rejected during registration
    def test_weak_password_is_rejected(self):
        invalid_data = self.registration_data.copy()
        invalid_data["password"] = "12345"

        response = self.client.post(
        self.registration_url,
        invalid_data,
        content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(
        User.objects.filter(email="sarah@example.com").exists()
       )

        self.assertFalse(
        Workspace.objects.filter(name="Sarah Consulting").exists()
     )

    # email normalization, strip whitespace, and convert to lowercase
    def test_email_is_normalized_during_registration(self):
        registration_data = self.registration_data.copy()
        registration_data["email"] = "  SARAH@EXAMPLE.COM  "

        response = self.client.post(
        self.registration_url,
        registration_data,
        content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(email="sarah@example.com")

        self.assertEqual(user.email, "sarah@example.com")
        self.assertEqual(user.username, "sarah@example.com")