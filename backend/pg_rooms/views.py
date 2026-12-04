
from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from .models import Room, Bed
from .serializers import RoomSerializer, BedSerializer
from accounts.permissions import IsPGOwner


class RoomListCreateView(generics.ListCreateAPIView):
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Room.objects.filter(
            property__owner=self.request.user,
            property__is_active=True
        ).prefetch_related("beds").order_by("-created_at")

    def perform_create(self, serializer):
        property_obj = serializer.validated_data["property"]

        if property_obj.owner_id != self.request.user.id:
            raise ValidationError({
                "property": "You cannot create rooms for another owner's property."
            })

        serializer.save()


class RoomDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Room.objects.filter(
            property__owner=self.request.user,
            property__is_active=True
        ).prefetch_related("beds")

    def perform_update(self, serializer):
        property_obj = serializer.validated_data.get(
            "property",
            serializer.instance.property
        )

        if property_obj.owner_id != self.request.user.id:
            raise ValidationError({
                "property": "You cannot move a room to another owner's property."
            })

        serializer.save()

    def perform_destroy(self, instance):
        # Prevent accidental deletion of rooms.
        # Use the INACTIVE status instead.
        instance.status = Room.Status.INACTIVE
        instance.save(update_fields=["status"])


class BedListCreateView(generics.ListCreateAPIView):
    serializer_class = BedSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Bed.objects.filter(
            room__property__owner=self.request.user,
            room__property__is_active=True
        ).select_related("room", "room__property").order_by("-created_at")

    def perform_create(self, serializer):
        room = serializer.validated_data["room"]

        if room.property.owner_id != self.request.user.id:
            raise ValidationError({
                "room": "You cannot add beds to another owner's room."
            })

        # Lock the room while checking capacity and creating a bed.
        with transaction.atomic():
            locked_room = Room.objects.select_for_update().get(
                pk=room.pk,
                property__owner=self.request.user
            )

            if locked_room.beds.count() >= locked_room.capacity:
                raise ValidationError({
                    "room": "This room has reached its maximum bed capacity."
                })

            serializer.save(room=locked_room)


class BedDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BedSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Bed.objects.filter(
            room__property__owner=self.request.user,
            room__property__is_active=True
        ).select_related("room", "room__property")

    def perform_update(self, serializer):
        room = serializer.validated_data.get(
            "room",
            serializer.instance.room
        )

        if room.property.owner_id != self.request.user.id:
            raise ValidationError({
                "room": "You cannot move a bed to another owner's room."
            })

        serializer.save()

    def perform_destroy(self, instance):
        # Preserve historical bed records.
        instance.status = Bed.Status.INACTIVE
        instance.save(update_fields=["status"])
