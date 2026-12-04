
from rest_framework import serializers
from .models import PGProperty


class PGPropertySerializer(serializers.ModelSerializer):

    rent_due_day = serializers.IntegerField(read_only=True)

    class Meta:
        model = PGProperty

        fields = [
            "id",
            "name",
            "address",
            "city",
            "state",
            "pincode",
            "contact_number",
            "rent_due_day",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "rent_due_day",
            "is_active",
            "created_at",
            "updated_at",
        ]


class PropertyBillingSettingsSerializer(serializers.ModelSerializer):

    property_id = serializers.IntegerField(
        source="id",
        read_only=True
    )

    property_name = serializers.CharField(
        source="name",
        read_only=True
    )

    rent_due_day = serializers.IntegerField(
        min_value=1,
        max_value=28,
        required=False,
        allow_null=True
    )

    default_notice_days = serializers.IntegerField(
        min_value=1,
        max_value=365,
        required=False,
        allow_null=True
    )

    class Meta:
        model = PGProperty

        fields = [
            "property_id",
            "property_name",
            "rent_due_day",
            "default_notice_days",
        ]