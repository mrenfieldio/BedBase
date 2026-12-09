from rest_framework import generics
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from .serializers import InvitationCreateSerializer
from accounts.permissions import IsPGOwner
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from .models import Invitation
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import Invitation
from memberships.models import PropertyMembership
from .serializers import ResidentInvitationCreateSerializer
from .models import Invitation, ResidentInvitation
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from residents.models import ResidentProfile
import logging
from invitations.services.resident_invitation_dispatch import (
    dispatch_resident_invitation,
)



User = get_user_model()

logger = logging.getLogger(__name__)

class SendInvitationView(generics.CreateAPIView):

    serializer_class = InvitationCreateSerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invitation = serializer.save()

        frontend_url = getattr(
            settings,
            "FRONTEND_URL",
            "http://localhost:5173"
        )

        invitation_link = (
            f"{frontend_url}/accept-invitation/{invitation.token}"
        )

        return Response(
            {
                "message": "Staff invitation created successfully",
                "invitation": {
                    "id": invitation.id,
                    "email": invitation.email,
                    "property": invitation.property.name,
                    "role": invitation.role,
                    "status": invitation.status,
                    "token": str(invitation.token),
                    "invitation_link": invitation_link,
                    "expires_at": invitation.expires_at,
                }
            },
            status=status.HTTP_201_CREATED
        )
        
class ValidateInvitationView(APIView):

    permission_classes = [AllowAny]

    def get(self, request, token):

        try:
            invitation = Invitation.objects.select_related(
                "property"
            ).get(token=token)

        except Invitation.DoesNotExist:
            return Response(
                {"error": "Invalid invitation link"},
                status=status.HTTP_404_NOT_FOUND
            )

        if invitation.status != Invitation.Status.PENDING:
            return Response(
                {"error": "This invitation is no longer available"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if invitation.expires_at <= timezone.now():

            invitation.status = Invitation.Status.EXPIRED
            invitation.save(update_fields=["status"])

            return Response(
                {"error": "Invitation has expired"},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "message": "Invitation is valid",
                "invitation": {
                    "email": invitation.email,
                    "property": invitation.property.name,
                    "role": invitation.role,
                    "expires_at": invitation.expires_at
                }
            },
            status=status.HTTP_200_OK
        )
        
class AcceptInvitationView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request, token):

        # Lock the invitation while processing acceptance
        try:
            invitation = Invitation.objects.select_for_update().select_related(
                "property"
            ).get(token=token)

        except Invitation.DoesNotExist:
            return Response(
                {"error": "Invalid invitation"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check invitation status
        if invitation.status != Invitation.Status.PENDING:
            return Response(
                {"error": "Invitation is no longer available"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check expiry
        if invitation.expires_at <= timezone.now():
            invitation.status = Invitation.Status.EXPIRED
            invitation.save(update_fields=["status"])

            return Response(
                {"error": "Invitation has expired"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Find an existing account using the invited email
        user = User.objects.filter(
            email__iexact=invitation.email
        ).first()

        if user:

            # Existing staff must authenticate first
            if not request.user.is_authenticated:
                return Response(
                    {
                        "error": "This email already has an account. Please log in before accepting the invitation."
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            if request.user.id != user.id:
                return Response(
                    {"error": "This invitation belongs to another account."},
                    status=status.HTTP_403_FORBIDDEN
                )

            if user.account_type != User.AccountType.STAFF:
                return Response(
                    {"error": "This account cannot accept a staff invitation."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        else:

            # New staff account creation
            if request.user.is_authenticated:
                return Response(
                    {
                        "error": "The logged-in account does not match this invitation."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            full_name = request.data.get("full_name")
            phone = request.data.get("phone")
            password = request.data.get("password")

            if not all([full_name, phone, password]):
                return Response(
                    {
                        "error": "Full name, phone and password are required."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check phone uniqueness
            if User.objects.filter(phone=phone).exists():
                return Response(
                    {"error": "This phone number is already registered."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user = User.objects.create_user(
                email=invitation.email,
                full_name=full_name,
                phone=phone,
                password=password,
                account_type=User.AccountType.STAFF
            )

        # Create property membership
        membership, created = PropertyMembership.objects.get_or_create(
            user=user,
            property=invitation.property,
            defaults={
                "role": invitation.role,
                "is_active": True
            }
        )

        if not created:
            if membership.is_active:
                return Response(
                    {"error": "You already have access to this property."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            membership.role = invitation.role
            membership.is_active = True
            membership.save(update_fields=["role", "is_active"])

        # Mark invitation as accepted
        invitation.status = Invitation.Status.ACCEPTED
        invitation.accepted_by = user
        invitation.accepted_at = timezone.now()
        invitation.save(
            update_fields=[
                "status",
                "accepted_by",
                "accepted_at"
            ]
        )

        return Response(
            {
                "message": "Invitation accepted successfully",
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "account_type": user.account_type
                },
                "membership": {
                    "property": invitation.property.name,
                    "role": invitation.role,
                    "is_active": membership.is_active
                }
            },
            status=status.HTTP_201_CREATED
        )


class SendResidentInvitationView(generics.CreateAPIView):

    serializer_class = ResidentInvitationCreateSerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invitation = serializer.save()

        frontend_url = getattr(
            settings,
            "FRONTEND_URL",
            "http://localhost:5173"
        )

        invitation_link = (
            f"{frontend_url}/resident-accept-invitation/"
            f"{invitation.token}"
        )

        delivery_result = None
        delivery_error = None

        try:
            delivery_result = dispatch_resident_invitation(invitation)

        except Exception:
            logger.exception(
                "Resident invitation notification failed. "
                "Invitation ID: %s",
                invitation.id,
            )
            delivery_error = (
                "Invitation created, but notification delivery failed."
            )

        return Response(
            {
                "message": "Resident invitation created successfully",

                "invitation": {
                    "id": invitation.id,
                    "email": invitation.email,
                    "property": invitation.property.name,
                    "status": invitation.status,
                    "token": str(invitation.token),
                    "invitation_link": invitation_link,
                    "expires_at": invitation.expires_at,
                },

                "delivery": {
                    "result": (
                        "SUBMITTED"
                        if delivery_result
                        else "FAILED"
                    ),
                    "error": delivery_error,
                },
            },
            status=status.HTTP_201_CREATED
        )



class ValidateResidentInvitationView(APIView):

    permission_classes = [AllowAny]

    def get(self, request, token):

        try:
            invitation = ResidentInvitation.objects.select_related(
                "property"
            ).get(token=token)

        except ResidentInvitation.DoesNotExist:
            return Response(
                {"error": "Invalid resident invitation link."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check invitation status
        if invitation.status != ResidentInvitation.Status.PENDING:
            return Response(
                {"error": "This invitation is no longer available."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check invitation expiry
        if invitation.expires_at <= timezone.now():

            invitation.status = ResidentInvitation.Status.EXPIRED
            invitation.save(update_fields=["status"])

            return Response(
                {"error": "This invitation has expired."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Return invitation details
        return Response(
            {
                "message": "Resident invitation is valid.",
                "invitation": {
                    "email": invitation.email,
                    "property": invitation.property.name,
                    "property_id": invitation.property_id,
                    "expires_at": invitation.expires_at
                }
            },
            status=status.HTTP_200_OK
        )
        

class AcceptResidentInvitationView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request, token):

        # Lock invitation to prevent simultaneous acceptance
        try:
            invitation = ResidentInvitation.objects.select_for_update().select_related(
                "property"
            ).get(token=token)

        except ResidentInvitation.DoesNotExist:
            return Response(
                {"error": "Invalid resident invitation."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check invitation status
        if invitation.status != ResidentInvitation.Status.PENDING:
            return Response(
                {"error": "This invitation is no longer available."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check expiry
        if invitation.expires_at <= timezone.now():
            invitation.status = ResidentInvitation.Status.EXPIRED
            invitation.save(update_fields=["status"])

            return Response(
                {"error": "This invitation has expired."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Find account using invited email
        user = User.objects.filter(
            email__iexact=invitation.email
        ).first()

        if user:

            # Existing account must authenticate
            if not request.user.is_authenticated:
                return Response(
                    {
                        "error": (
                            "An account already exists with this email. "
                            "Please log in before accepting the invitation."
                        )
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure invitation belongs to logged-in user
            if request.user.id != user.id:
                return Response(
                    {"error": "This invitation belongs to another account."},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Only resident accounts can accept resident invitations
            if user.account_type != "RESIDENT":
                return Response(
                    {"error": "This account cannot accept a resident invitation."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not user.is_active:
                return Response(
                    {"error": "This account is inactive."},
                    status=status.HTTP_403_FORBIDDEN
                )

        else:

            # New registration must not be performed while logged in
            if request.user.is_authenticated:
                return Response(
                    {
                        "error": (
                            "Please log out before registering "
                            "a new resident account."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            full_name = request.data.get("full_name", "").strip()
            phone = request.data.get("phone", "").strip()
            password = request.data.get("password")

            if not full_name or not phone or not password:
                return Response(
                    {
                        "error": "Full name, phone and password are required."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check phone uniqueness
            if User.objects.filter(phone=phone).exists():
                return Response(
                    {"error": "This phone number is already registered."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate password using Django password validators
            temporary_user = User(
                email=invitation.email,
                full_name=full_name,
                phone=phone
            )

            try:
                validate_password(password, user=temporary_user)
            except DjangoValidationError as error:
                return Response(
                    {"password": error.messages},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Create resident account
            user = User.objects.create_user(
                email=invitation.email,
                full_name=full_name,
                phone=phone,
                password=password,
                account_type="RESIDENT"
            )

        # Create resident profile if it does not already exist
        profile, created = ResidentProfile.objects.get_or_create(
            user=user
        )

        # Accept invitation
        invitation.status = ResidentInvitation.Status.ACCEPTED
        invitation.accepted_by = user
        invitation.accepted_at = timezone.now()

        invitation.save(
            update_fields=[
                "status",
                "accepted_by",
                "accepted_at"
            ]
        )

        return Response(
            {
                "message": "Resident invitation accepted successfully.",
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "account_type": user.account_type
                },
                "resident_profile": {
                    "id": profile.id,
                    "created": created
                },
                "property": invitation.property.name
            },
            status=status.HTTP_201_CREATED
        )


