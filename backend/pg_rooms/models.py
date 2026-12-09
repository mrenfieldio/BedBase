
from django.db import models
from django.conf import settings


class Room(models.Model):

    class RoomType(models.TextChoices):
        SINGLE = "SINGLE", "Single Sharing"
        DOUBLE = "DOUBLE", "Double Sharing"
        TRIPLE = "TRIPLE", "Triple Sharing"
        FOUR_SHARING = "FOUR_SHARING", "Four Sharing"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        INACTIVE = "INACTIVE", "Inactive"

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.CASCADE,
        related_name="rooms"
    )

    room_number = models.CharField(max_length=30)

    floor = models.CharField(
        max_length=30,
        blank=True,
        null=True
    )

    room_type = models.CharField(
        max_length=20,
        choices=RoomType.choices
    )

    capacity = models.PositiveIntegerField()

    monthly_rent = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["property", "room_number"],
                name="unique_room_number_per_property"
            ),
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0),
                name="room_capacity_must_be_positive"
            ),
        ]

    def __str__(self):
        return f"{self.property.name} - Room {self.room_number}"


class Bed(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        OCCUPIED = "OCCUPIED", "Occupied"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        INACTIVE = "INACTIVE", "Inactive"

    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        related_name="beds"
    )

    bed_number = models.CharField(max_length=30)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["room", "bed_number"],
                name="unique_bed_number_per_room"
            )
        ]

    def __str__(self):
        return f"Room {self.room.room_number} - Bed {self.bed_number}"
