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

        # 1. Validate request
        if not credential:
            return Response(
                {"error": "Google credential is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if intent not in ["login", "signup"]:
            return Response(
                {"error": "Invalid authentication intent."},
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

        # 3. Find the account by Google ID first, then email
        user = User.objects.filter(google_id=google_id).first()

        if user is None:
            user = User.objects.filter(email=email).first()

        # ==========================================
        # 4. GOOGLE SIGN UP
        # ==========================================
        if intent == "signup":

            # Do not allow an existing account to register again.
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

            # Create a new OWNER account.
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
        # 5. GOOGLE SIGN IN
        # ==========================================
        elif intent == "login":

            # Do not automatically register unknown users.
            if user is None:
                return Response(
                    {
                        "error": (
                            "No account found with this email. "
                            "Please sign up first."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND
                )

            # Do not allow inactive accounts to log in.
            if not user.is_active:
                return Response(
                    {
                        "error": (
                            "Your account is inactive. "
                            "Please contact the administrator."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Link Google identity to an existing email/password account.
            if not user.google_id:
                user.google_id = google_id
                user.email_verified = True
                user.save(
                    update_fields=["google_id", "email_verified"]
                )

            # Reject accounts linked to another Google identity.
            elif user.google_id != google_id:
                return Response(
                    {
                        "error": (
                            "This account is linked to another Google account."
                        )
                    },
                    status=status.HTTP_409_CONFLICT
                )

        # 6. Generate JWT tokens only after successful authentication.
        refresh = RefreshToken.for_user(user)

        return Response(
            {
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
            },
            status=status.HTTP_200_OK
        )
