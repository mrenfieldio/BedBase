
from datetime import datetime
from decimal import Decimal

from rest_framework import serializers


class OwnerDashboardQuerySerializer(serializers.Serializer):
    property_id = serializers.IntegerField(
        required=False,
        min_value=1,
    )

    month = serializers.CharField(
        required=False,
        max_length=7,
    )

    def validate_month(self, value):
        try:
            parsed_month = datetime.strptime(value, "%Y-%m").date()
            return parsed_month.replace(day=1)
        except ValueError:
            raise serializers.ValidationError(
                "Month must use YYYY-MM format, for example 2026-12."
            )


class OwnerDashboardSummarySerializer(serializers.Serializer):
    total_properties = serializers.IntegerField()
    occupied_beds = serializers.IntegerField()
    total_beds = serializers.IntegerField()
    occupancy_percentage = serializers.FloatField()

    monthly_collection = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
    )

    pending_rent = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
    )
