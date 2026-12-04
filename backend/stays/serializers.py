
from rest_framework import serializers
from .models import Stay
from .services import allocate_bed
from residents.models import ResidentProfile
from properties.models import PGProperty
from pg_rooms.models import Bed
from decimal import Decimal


class StayCreateSerializer(serializers.Serializer):

    resident = serializers.PrimaryKeyRelatedField(
        queryset=ResidentProfile.objects.filter(
            user__account_type="RESIDENT",
            user__is_active=True
        )
    )

    property = serializers.PrimaryKeyRelatedField(
        queryset=PGProperty.objects.filter(is_active=True)
    )

    bed = serializers.PrimaryKeyRelatedField(
        queryset=Bed.objects.all()
    )

    move_in_date = serializers.DateField()

    expected_move_out_date = serializers.DateField(
        required=False,
        allow_null=True
    )

    monthly_rent = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01")
        )

    def validate(self, attrs):

        request = self.context["request"]
        owner = request.user

        property_obj = attrs["property"]
        bed = attrs["bed"]

        if property_obj.owner_id != owner.id:
            raise serializers.ValidationError({
                "property": "You do not own this property."
            })

        if bed.room.property_id != property_obj.id:
            raise serializers.ValidationError({
                "bed": "This bed does not belong to the selected property."
            })

        expected_date = attrs.get("expected_move_out_date")

        if expected_date and expected_date < attrs["move_in_date"]:
            raise serializers.ValidationError({
                "expected_move_out_date":
                    "Move-out date cannot be before move-in date."
            })

        return attrs

    def create(self, validated_data):

        request = self.context["request"]

        return allocate_bed(
            resident_id=validated_data["resident"].id,
            property_id=validated_data["property"].id,
            bed_id=validated_data["bed"].id,
            move_in_date=validated_data["move_in_date"],
            expected_move_out_date=validated_data.get(
                "expected_move_out_date"
            ),
            monthly_rent=validated_data["monthly_rent"],
            owner=request.user
        )


class StaySerializer(serializers.ModelSerializer):

    resident_name = serializers.CharField(
        source="resident.user.full_name",
        read_only=True
    )

    resident_email = serializers.EmailField(
        source="resident.user.email",
        read_only=True
    )

    property_name = serializers.CharField(
        source="property.name",
        read_only=True
    )

    room_number = serializers.CharField(
        source="bed.room.room_number",
        read_only=True
    )

    bed_number = serializers.CharField(
        source="bed.bed_number",
        read_only=True
    )

    class Meta:
        model = Stay

        fields = [
            "id",
            "resident",
            "resident_name",
            "resident_email",
            "property",
            "property_name",
            "bed",
            "room_number",
            "bed_number",
            "move_in_date",
            "expected_move_out_date",
            "actual_move_out_date",
            "monthly_rent",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields
