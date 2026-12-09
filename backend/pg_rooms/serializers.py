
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
        room = attrs.get(
            "room",
            getattr(self.instance, "room", None)
        )

        bed_number = attrs.get(
            "bed_number",
            getattr(self.instance, "bed_number", None)
        )

        if not room:
            return attrs

        # Prevent adding or moving beds into inactive rooms.
        if room.status != Room.Status.ACTIVE:
            raise serializers.ValidationError({
                "room": "Beds can only be managed in active rooms."
            })

        # Check duplicate bed numbers within the same room.
        existing_bed = Bed.objects.filter(
            room=room,
            bed_number=bed_number
        )

        if self.instance:
            existing_bed = existing_bed.exclude(
                pk=self.instance.pk
            )

        if existing_bed.exists():
            raise serializers.ValidationError({
                "bed_number": (
                    "This bed number already exists in this room."
                )
            })

        # Check capacity during both creation and room changes.
        existing_beds = room.beds.all()

        if self.instance:
            existing_beds = existing_beds.exclude(
                pk=self.instance.pk
            )

        if existing_beds.count() >= room.capacity:
            raise serializers.ValidationError({
                "room": "This room has reached its maximum bed capacity."
            })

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
        validators = []

    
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

        # Check duplicate room number within the same property
        property_obj = attrs.get(
            "property",
            self.instance.property if self.instance else None
        )

        room_number = attrs.get(
            "room_number",
            self.instance.room_number if self.instance else None
        )

        if property_obj and room_number:
            existing_room = Room.objects.filter(
                property=property_obj,
                room_number=room_number
            )

            # Exclude the current room while editing
            if self.instance:
                existing_room = existing_room.exclude(
                    pk=self.instance.pk
                )

            if existing_room.exists():
                raise serializers.ValidationError({
                    "room_number": (
                        f"Room number '{room_number}' already exists "
                        f"in {property_obj.name}. Please enter a different room number."
                    )
                })

        return attrs

