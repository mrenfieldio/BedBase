from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import EmailOTP
from .utils import send_email_otp
from django.contrib.auth.hashers import check_password
from django.utils import timezone

User = get_user_model()


class OwnerRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "phone",
            "password",
        ]

    def create(self, validated_data):

        email = validated_data["email"]

        user = User.objects.create_user(
            full_name=validated_data["full_name"],
            email=email,
            phone=validated_data["phone"],
            password=validated_data["password"],
            account_type=User.AccountType.OWNER
        )

        EmailOTP.objects.filter(
            email=email
        ).update(
            consumed_at=timezone.now()
        )

        return user
    
    
    def validate_email(self, value):

        email = value.strip().lower()

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        otp_record = EmailOTP.objects.filter(
            email=email
        ).first()

        if not otp_record:
            raise serializers.ValidationError(
                "Please verify your email first."
            )

        if not otp_record.verified_at:
            raise serializers.ValidationError(
                "Please verify your email first."
            )

        if otp_record.consumed_at:
            raise serializers.ValidationError(
                "Email verification has already been used."
            )

        if otp_record.is_expired():
            raise serializers.ValidationError(
                "Email verification has expired. Please verify again."
            )

        return email
    
class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "phone",
            "account_type",
            "email_verified",
            "created_at",
        ]
        read_only_fields = fields
    
class SendOTPSerializer(serializers.Serializer):

    email = serializers.EmailField()

    def validate_email(self, value):

        email = value.strip().lower()

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return email

    def create(self, validated_data):

        email = validated_data["email"]

        send_email_otp(email)

        return validated_data

class VerifyOTPSerializer(serializers.Serializer):

    email = serializers.EmailField()

    otp = serializers.CharField(
        min_length=6,
        max_length=6
    )

    def validate(self, attrs):

        email = attrs["email"].strip().lower()
        otp = attrs["otp"]

        try:
            otp_record = EmailOTP.objects.get(
                email=email
            )
        except EmailOTP.DoesNotExist:
            raise serializers.ValidationError(
                "Please request an OTP first."
            )

        if otp_record.consumed_at:
            raise serializers.ValidationError(
                "This OTP has already been used."
            )

        if otp_record.verified_at:
            raise serializers.ValidationError(
                "This email has already been verified."
            )

        if otp_record.is_expired():
            raise serializers.ValidationError(
                "OTP has expired. Please request a new OTP."
            )

        if otp_record.attempts >= 5:
            raise serializers.ValidationError(
                "Maximum OTP attempts exceeded. Request a new OTP."
            )

        if not check_password(otp, otp_record.otp_hash):

            otp_record.attempts += 1
            otp_record.save(update_fields=["attempts"])

            raise serializers.ValidationError(
                "Invalid OTP."
            )

        otp_record.verified_at = timezone.now()

        otp_record.save(update_fields=["verified_at"])

        return attrs