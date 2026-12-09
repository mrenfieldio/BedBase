from datetime import timedelta

from django.utils import timezone
from django.contrib.auth import get_user_model

from rest_framework import serializers

from .models import Invitation, ResidentInvitation
from properties.models import PGProperty
from memberships.models import PropertyMembership


User = get_user_model()


class InvitationCreateSerializer(serializers.ModelSerializer):

    property = serializers.PrimaryKeyRelatedField(
        queryset=PGProperty.objects.filter(is_active=True)
    )

    class Meta:
        model = Invitation
        fields = [
            "property",
            "email",
            "role",
        ]

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):

        request = self.context["request"]

        property_obj = attrs["property"]
        email = attrs["email"]
        role = attrs["role"]

        # Check property ownership
        if property_obj.owner_id != request.user.id:
            raise serializers.ValidationError(
                "You cannot invite staff to another owner's property."
            )

        # Prevent inviting existing owners or residents as staff
        existing_user = User.objects.filter(email__iexact=email).first()

        if existing_user and existing_user.account_type != "STAFF":
            raise serializers.ValidationError(
                "This email already belongs to an account that cannot be invited as staff."
            )

        # Prevent duplicate active memberships
        if existing_user:
            membership_exists = PropertyMembership.objects.filter(
                user=existing_user,
                property=property_obj,
                is_active=True
            ).exists()

            if membership_exists:
                raise serializers.ValidationError(
                    "This user already has an active membership in this property."
                )

        # Prevent duplicate pending invitations
        pending_invitation = Invitation.objects.filter(
            property=property_obj,
            email__iexact=email,
            status=Invitation.Status.PENDING,
            expires_at__gt=timezone.now()
        ).exists()

        if pending_invitation:
            raise serializers.ValidationError(
                "A pending invitation already exists for this email and property."
            )

        return attrs

    def create(self, validated_data):

        request = self.context["request"]

        invitation = Invitation.objects.create(
            **validated_data,
            invited_by=request.user,
            expires_at=timezone.now() + timedelta(days=7)
        )

        return invitation



class ResidentInvitationCreateSerializer(serializers.ModelSerializer):

    property = serializers.PrimaryKeyRelatedField(
        queryset=PGProperty.objects.filter(is_active=True)
    )
    
    resident_name = serializers.CharField(
        max_length=150,
        required=True,
        trim_whitespace=True
    )

    phone = serializers.CharField(
        max_length=20,
        required=True
    )

    whatsapp_consent = serializers.BooleanField(
        required=False,
        default=False
    )

    class Meta:
        model = ResidentInvitation
        fields = [
            "property",
            "resident_name",
            "email",
            "phone",
            "whatsapp_consent",
        ]

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        import phonenumbers
        from phonenumbers import PhoneNumberFormat

        try:
            parsed_number = phonenumbers.parse(
                value.strip(),
                "IN"
            )
        except phonenumbers.NumberParseException:
            raise serializers.ValidationError(
                "Enter a valid phone number with country code."
            )

        if not phonenumbers.is_valid_number(parsed_number):
            raise serializers.ValidationError(
                "Enter a valid phone number."
            )

        return phonenumbers.format_number(
            parsed_number,
            PhoneNumberFormat.E164
        )

    def validate(self, attrs):

        request = self.context["request"]

        property_obj = attrs["property"]
        email = attrs["email"]

        # Check property ownership
        if property_obj.owner_id != request.user.id:
            raise serializers.ValidationError({
                "property": (
                    "You cannot invite residents to another owner's property."
                )
            })

        # Check existing account type
        existing_user = User.objects.filter(
            email__iexact=email
        ).first()

        if existing_user and existing_user.account_type != "RESIDENT":
            raise serializers.ValidationError({
                "email": (
                    "This email already belongs to a non-resident account."
                )
            })

        # Prevent duplicate pending invitations
        pending_invitation = ResidentInvitation.objects.filter(
            property=property_obj,
            email__iexact=email,
            status=ResidentInvitation.Status.PENDING,
            expires_at__gt=timezone.now()
        ).exists()

        if pending_invitation:
            raise serializers.ValidationError({
                "email": (
                    "A pending resident invitation already exists "
                    "for this property."
                )
            })

        return attrs

    def create(self, validated_data):

        request = self.context["request"]

        whatsapp_consent = validated_data.get(
            "whatsapp_consent",
            False
        )

        invitation = ResidentInvitation.objects.create(
            **validated_data,
            invited_by=request.user,
            expires_at=timezone.now() + timedelta(days=7),
            whatsapp_consent_at=(
                timezone.now() if whatsapp_consent else None
            )
        )

        return invitation
