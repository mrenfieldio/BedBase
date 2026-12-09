
from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from .models import Room, Bed
from .serializers import RoomSerializer, BedSerializer
from accounts.permissions import IsPGOwner
from django.db.models import Count, Q
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound


class RoomListCreateView(generics.ListCreateAPIView):
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    
    def get_queryset(self):
        queryset = Room.objects.filter(
            property__owner=self.request.user,
            property__is_active=True,
            status=Room.Status.ACTIVE
        ).prefetch_related("beds").order_by("-created_at")

        property_id = self.request.query_params.get("property_id")
        floor = self.request.query_params.get("floor")

        if property_id:
            try:
                property_id = int(property_id)
            except (TypeError, ValueError):
                raise ValidationError({
                    "property_id": "Enter a valid property ID."
                })

            if not queryset.filter(property_id=property_id).exists():
                raise NotFound("Property not found.")

            queryset = queryset.filter(property_id=property_id)

        if floor:
            if floor == "Unassigned":
                queryset = queryset.filter(
                    Q(floor__isnull=True) | Q(floor="")
                )
            else:
                queryset = queryset.filter(floor=floor)

        return queryset.order_by("room_number")


    
    def perform_create(self, serializer):
        property_obj = serializer.validated_data["property"]

        if property_obj.owner_id != self.request.user.id:
            raise ValidationError({
                "property": "You cannot create rooms for another owner's property."
            })

        # Create the room and its beds in a single transaction.
        with transaction.atomic():
            room = serializer.save()

            # Automatically create beds based on room capacity.
            for bed_number in range(1, room.capacity + 1):
                Bed.objects.create(
                    room=room,
                    bed_number=str(bed_number),
                    status=Bed.Status.AVAILABLE
                )



class RoomDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Room.objects.filter(
            property__owner=self.request.user,
            property__is_active=True
        ).prefetch_related("beds")

    
    def perform_update(self, serializer):
        with transaction.atomic():
            room = Room.objects.select_for_update().get(
                pk=serializer.instance.pk,
                property__owner=self.request.user,
                property__is_active=True
            )

            # Prevent editing inactive rooms.
            if room.status == Room.Status.INACTIVE:
                raise ValidationError({
                    "status": "Inactive rooms cannot be edited."
                })

            # Do not allow moving a room to another property.
            if "property" in serializer.validated_data:
                if serializer.validated_data["property"].pk != room.property_id:
                    raise ValidationError({
                        "property": "A room cannot be moved to another property."
                    })

            new_status = serializer.validated_data.get(
                "status",
                room.status
            )

            # Prevent changing room status while it has occupied beds.
            if new_status != Room.Status.ACTIVE:
                if room.beds.filter(
                    status=Bed.Status.OCCUPIED
                ).exists():
                    raise ValidationError({
                        "status": (
                            "This room contains occupied beds. "
                            "Vacate all beds before changing its status."
                        )
                    })

            # Update using the locked instance.
            serializer.instance = room
            serializer.save()

    
    def perform_destroy(self, instance):
        with transaction.atomic():
            room = Room.objects.select_for_update().get(
                pk=instance.pk,
                property__owner=self.request.user,
                property__is_active=True
            )

            if room.beds.filter(
                status=Bed.Status.OCCUPIED
            ).exists():
                raise ValidationError(
                    "This room contains occupied beds. "
                    "Vacate all beds before deactivating the room."
                )

            if room.status == Room.Status.INACTIVE:
                raise ValidationError(
                    "This room is already inactive."
                )

            room.status = Room.Status.INACTIVE
            room.save(update_fields=["status", "updated_at"])



class BedListCreateView(generics.ListCreateAPIView):
    serializer_class = BedSerializer
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        queryset = Bed.objects.filter(
            room__property__owner=self.request.user,
            room__property__is_active=True
        ).select_related("room", "room__property")

        room_id = self.request.query_params.get("room_id")

        if room_id:
            queryset = queryset.filter(room_id=room_id)

        return queryset.order_by("-created_at")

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
        with transaction.atomic():
            current_bed = Bed.objects.select_for_update().get(
                pk=serializer.instance.pk,
                room__property__owner=self.request.user,
                room__property__is_active=True
            )
            if current_bed.status == Bed.Status.INACTIVE:
                raise ValidationError({
                    "status": "Inactive beds cannot be edited."
                })
            destination_room = serializer.validated_data.get(
                "room",
                current_bed.room
            )

            room_ids = sorted({
                current_bed.room_id,
                destination_room.pk
            })

            locked_rooms = {
                room.pk: room
                for room in Room.objects.select_for_update().filter(
                    pk__in=room_ids,
                    property__owner=self.request.user,
                    property__is_active=True
                ).order_by("pk")
            }

            if len(locked_rooms) != len(room_ids):
                raise ValidationError({
                    "room": "Invalid room or property."
                })

            source_room = locked_rooms[current_bed.room_id]
            destination_room = locked_rooms[destination_room.pk]
            
            requested_status = serializer.validated_data.get("status")

            if requested_status == Bed.Status.OCCUPIED:
                raise ValidationError({
                    "status": (
                        "Bed occupancy is managed automatically "
                        "through resident check-in."
                    )
                })

            if current_bed.status == Bed.Status.OCCUPIED:
                if (
                    destination_room.pk != source_room.pk
                    or "bed_number" in serializer.validated_data
                    or (
                        "status" in serializer.validated_data
                        and serializer.validated_data["status"]
                        != Bed.Status.OCCUPIED
                    )
                ):
                    raise ValidationError(
                        "Occupied beds cannot be moved, renamed, "
                        "or have their status changed manually."
                    )

            if destination_room.status != Room.Status.ACTIVE:
                raise ValidationError({
                    "room": "Beds can only be assigned to active rooms."
                })

            if destination_room.pk != source_room.pk:
                existing_count = Bed.objects.filter(
                    room=destination_room
                ).exclude(pk=current_bed.pk).count()

                if existing_count >= destination_room.capacity:
                    raise ValidationError({
                        "room": "This room has reached its maximum bed capacity."
                    })

            serializer.save()


    
    def perform_destroy(self, instance):
        with transaction.atomic():
            bed = Bed.objects.select_for_update().get(
                pk=instance.pk,
                room__property__owner=self.request.user,
                room__property__is_active=True
            )

            if bed.status == Bed.Status.OCCUPIED:
                raise ValidationError(
                    "Occupied beds cannot be deactivated. "
                    "Vacate the bed first."
                )

            if bed.status == Bed.Status.INACTIVE:
                raise ValidationError(
                    "This bed is already inactive."
                )

            bed.status = Bed.Status.INACTIVE
            bed.save(update_fields=["status", "updated_at"])
            




class BedReactivateView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def patch(self, request, pk):
        with transaction.atomic():
            try:
                bed = Bed.objects.select_for_update().get(
                    pk=pk,
                    room__property__owner=request.user,
                    room__property__is_active=True
                )
            except Bed.DoesNotExist:
                raise NotFound("Bed not found.")

            if bed.status != Bed.Status.INACTIVE:
                raise ValidationError({
                    "status": "Only inactive beds can be reactivated."
                })

            if bed.room.status != Room.Status.ACTIVE:
                raise ValidationError({
                    "room": "Cannot reactivate a bed in an inactive room."
                })

            bed.status = Bed.Status.AVAILABLE
            bed.save(update_fields=["status", "updated_at"])

            serializer = BedSerializer(bed)
            return Response({
                "message": "Bed reactivated successfully.",
                "bed": serializer.data
            })



class FloorSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get(self, request):
        property_id = request.query_params.get("property_id")

        if not property_id:
            raise ValidationError({
                "property_id": "This field is required."
            })

        try:
            property_id = int(property_id)
        except (TypeError, ValueError):
            raise ValidationError({
                "property_id": "Enter a valid property ID."
            })

        from properties.models import PGProperty

        try:
            property_obj = PGProperty.objects.get(
                pk=property_id,
                owner=request.user,
                is_active=True
            )
        except PGProperty.DoesNotExist:
            raise NotFound("Property not found.")

        rooms = Room.objects.filter(
            property=property_obj,
            status=Room.Status.ACTIVE
        ).prefetch_related("beds")

        floor_data = {}

        for room in rooms:
            floor_name = room.floor.strip() if room.floor else "Unassigned"

            if not floor_name:
                floor_name = "Unassigned"

            if floor_name not in floor_data:
                floor_data[floor_name] = {
                    "floor": floor_name,
                    "total_rooms": 0,
                    "total_beds": 0,
                    "occupied_beds": 0,
                    "reserved_beds": 0,
                    "available_beds": 0,
                    "maintenance_beds": 0,
                }

            floor = floor_data[floor_name]

            floor["total_rooms"] += 1

            for bed in room.beds.all():
                if bed.status == Bed.Status.INACTIVE:
                    continue

                floor["total_beds"] += 1

                if bed.status == Bed.Status.OCCUPIED:
                    floor["occupied_beds"] += 1

                elif bed.status == Bed.Status.RESERVED:
                    floor["reserved_beds"] += 1

                elif bed.status == Bed.Status.AVAILABLE:
                    floor["available_beds"] += 1

                elif bed.status == Bed.Status.MAINTENANCE:
                    floor["maintenance_beds"] += 1

        floors = sorted(
            floor_data.values(),
            key=lambda item: item["floor"].lower()
        )

        return Response({
            "property": {
                "id": property_obj.id,
                "name": property_obj.name,
            },
            "floors": floors,
        })


