from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from .serializers import OwnerRegistrationSerializer
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .serializers import UserProfileSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from .google_auth import verify_google_token
from .serializers import (SendOTPSerializer,VerifyOTPSerializer)
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from invitations.models import ResidentInvitation
from residents.models import ResidentProfile
from django.core.exceptions import ValidationError as DjangoValidationError


User = get_user_model()
class OwnerRegistrationView(generics.CreateAPIView):
    serializer_class = OwnerRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "message": "Owner registered successfully",
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "phone": user.phone,
                    "account_type": user.account_type,
                },
            },
            status=status.HTTP_201_CREATED,
        )
        
    
        
    
        
class CurrentUserView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserProfileSerializer(request.user)

        return Response({
            "message": "User details retrieved successfully",
            "user": serializer.data
        })

class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"error": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(refresh_token)

            # Ensure the refresh token belongs to this user
            if str(token["user_id"]) != str(request.user.id):
                return Response(
                    {"error": "Invalid refresh token"},
                    status=status.HTTP_403_FORBIDDEN
                )

            token.blacklist()

            return Response(
                {"message": "Logged out successfully"},
                status=status.HTTP_200_OK
            )

        except TokenError:
            return Response(
                {"error": "Invalid or expired refresh token"},
                status=status.HTTP_400_BAD_REQUEST
            )
class SendOTPView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = SendOTPSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            serializer.save()

            return Response(
                {
                    "message": "OTP sent successfully to your email."
                },
                status=status.HTTP_200_OK
            )

        except ValueError as error:

            return Response(
                {"error": str(error)},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )


class VerifyOTPView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = VerifyOTPSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        return Response(
            {
                "message": "Email verified successfully.",
                "verified": True
            },
            status=status.HTTP_200_OK
        )
        







class GoogleAuthenticationView(APIView):

    permission_classes = [AllowAny]
    authentication_classes = []

    @transaction.atomic
    def post(self, request):

        credential = request.data.get("credential")
        intent = request.data.get("intent", "login")
        phone = (request.data.get("phone") or "").strip()
        invitation_token = request.data.get("invitation_token")

        # 1. Validate request
        if not credential:
            return Response(
                {"error": "Google credential is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if intent not in ["login", "signup", "resident_invitation"]:
            return Response(
                {"error": "Invalid authentication intent."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if intent == "resident_invitation" and not invitation_token:
            return Response(
                {"error": "Resident invitation token is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 2. Verify Google credential
        try:
            google_data = verify_google_token(credential)

        except ValueError:
            return Response(
                {"error": "Invalid or expired Google credential."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        except Exception:
            return Response(
                {"error": "Unable to verify Google account."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        email = google_data["email"]
        google_id = google_data["google_id"]

        # 3. Find existing account
        user = User.objects.select_for_update().filter(
            google_id=google_id
        ).first()

        if user is None:
            user = User.objects.select_for_update().filter(
                email__iexact=email
            ).first()

        # ==========================================
        # 4. OWNER GOOGLE SIGNUP
        # ==========================================
        if intent == "signup":

            if user is not None:
                return Response(
                    {
                        "error": (
                            "This email is already registered. "
                            "Please sign in instead."
                        )
                    },
                    status=status.HTTP_409_CONFLICT
                )

            user = User.objects.create_user(
                full_name=google_data["full_name"],
                email=email,
                phone=phone or None,
                password=None,
                account_type=User.AccountType.OWNER,
            )

            user.google_id = google_id
            user.email_verified = True
            user.save(
                update_fields=["google_id", "email_verified"]
            )

        # ==========================================
        # 5. EXISTING ACCOUNT GOOGLE LOGIN
        # ==========================================
        elif intent == "login":

            if user is None:
                return Response(
                    {
                        "error": (
                            "No account found with this email. "
                            "Please sign up or accept your invitation first."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND
                )

            if not user.is_active:
                return Response(
                    {"error": "Your account is inactive."},
                    status=status.HTTP_403_FORBIDDEN
                )

            if not user.google_id:
                user.google_id = google_id
                user.email_verified = True
                user.save(
                    update_fields=["google_id", "email_verified"]
                )

            elif user.google_id != google_id:
                return Response(
                    {
                        "error": (
                            "This account is linked to another Google account."
                        )
                    },
                    status=status.HTTP_409_CONFLICT
                )

        # ==========================================
        # 6. RESIDENT INVITATION GOOGLE REGISTRATION
        # ==========================================
        elif intent == "resident_invitation":

            # Lock invitation to prevent simultaneous acceptance.
            try:
                invitation = ResidentInvitation.objects.select_for_update().select_related(
                    "property"
                ).get(token=invitation_token)

            except (ResidentInvitation.DoesNotExist, ValueError, TypeError,DjangoValidationError):
                return Response(
                    {"error": "Invalid resident invitation."},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Check invitation status.
            if invitation.status != ResidentInvitation.Status.PENDING:
                return Response(
                    {"error": "This invitation is no longer available."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check invitation expiry.
            if invitation.expires_at <= timezone.now():
                invitation.status = ResidentInvitation.Status.EXPIRED
                invitation.save(update_fields=["status"])

                return Response(
                    {"error": "This invitation has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Google email must match invitation email.
            if invitation.email.strip().lower() != email:
                return Response(
                    {
                        "error": (
                            "Your Google email does not match "
                            "the invited email address."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Existing account must be a resident.
            if user is not None:

                if user.account_type != User.AccountType.RESIDENT:
                    return Response(
                        {
                            "error": (
                                "This email belongs to an account "
                                "that cannot accept a resident invitation."
                            )
                        },
                        status=status.HTTP_409_CONFLICT
                    )

                if not user.is_active:
                    return Response(
                        {"error": "Your resident account is inactive."},
                        status=status.HTTP_403_FORBIDDEN
                    )

                # Do not link another Google identity.
                if user.google_id and user.google_id != google_id:
                    return Response(
                        {
                            "error": (
                                "This account is linked to another Google account."
                            )
                        },
                        status=status.HTTP_409_CONFLICT
                    )

                # Link Google identity if not already linked.
                if not user.google_id:
                    user.google_id = google_id
                    user.email_verified = True
                    user.save(
                        update_fields=["google_id", "email_verified"]
                    )

            else:

                # Use invitation phone if supplied; otherwise use request phone.
                resident_phone = phone or (invitation.phone or "").strip()

                if not resident_phone:
                    return Response(
                        {
                            "error": (
                                "Phone number is required to register "
                                "your resident account."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if User.objects.filter(phone=resident_phone).exists():
                    return Response(
                        {
                            "error": (
                                "This phone number is already registered."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                user = User.objects.create_user(
                    full_name=google_data["full_name"],
                    email=email,
                    phone=resident_phone,
                    password=None,
                    account_type=User.AccountType.RESIDENT,
                )

                user.google_id = google_id
                user.email_verified = True
                user.save(
                    update_fields=["google_id", "email_verified"]
                )

            # Create resident profile.
            profile, profile_created = ResidentProfile.objects.get_or_create(
                user=user
            )

            # Accept invitation.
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

        # ==========================================
        # 7. GENERATE JWT TOKENS
        # ==========================================
        refresh = RefreshToken.for_user(user)

        response_data = {
            "message": "Google authentication successful.",
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "account_type": user.account_type,
                "phone": user.phone,
            },
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }

        if intent == "resident_invitation":
            response_data["resident_profile"] = {
                "id": profile.id,
                "created": profile_created,
            }
            response_data["property"] = invitation.property.name

        return Response(
            response_data,
            status=status.HTTP_200_OK
        )
