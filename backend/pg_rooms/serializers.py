
from rest_framework import serializers
from .models import Room, Bed


class BedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bed
        fields = [
            "id",
            "room",
            "bed_number",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        room = attrs.get("room", getattr(self.instance, "room", None))
        bed_number = attrs.get(
            "bed_number",
            getattr(self.instance, "bed_number", None)
        )

        if room:
            existing_bed = Bed.objects.filter(
                room=room,
                bed_number=bed_number
            )

            if self.instance:
                existing_bed = existing_bed.exclude(pk=self.instance.pk)

            if existing_bed.exists():
                raise serializers.ValidationError({
                    "bed_number": "This bed number already exists in this room."
                })

            if self.instance is None:
                current_beds = room.beds.count()
                if current_beds >= room.capacity:
                    raise serializers.ValidationError(
                        "This room has reached its maximum bed capacity."
                    )

        return attrs


class RoomSerializer(serializers.ModelSerializer):
    beds = BedSerializer(many=True, read_only=True)
    total_beds = serializers.IntegerField(
        source="beds.count",
        read_only=True
    )

    class Meta:
        model = Room
        fields = [
            "id",
            "property",
            "room_number",
            "floor",
            "room_type",
            "capacity",
            "monthly_rent",
            "status",
            "total_beds",
            "beds",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        capacity = attrs.get(
            "capacity",
            getattr(self.instance, "capacity", None)
        )

        if self.instance and capacity is not None:
            existing_beds = self.instance.beds.count()

            if capacity < existing_beds:
                raise serializers.ValidationError({
                    "capacity": (
                        f"This room already has {existing_beds} beds. "
                        "Capacity cannot be lower than the existing bed count."
                    )
                })

        return attrs
