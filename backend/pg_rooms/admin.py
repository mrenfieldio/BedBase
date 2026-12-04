from django.contrib import admin
from .models import Room, Bed


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = (
        "room_number",
        "property",
        "room_type",
        "capacity",
        "monthly_rent",
        "status",
    )
    list_filter = ("room_type", "status", "property")
    search_fields = ("room_number", "property__name")


@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = (
        "bed_number",
        "room",
        "status",
    )
    list_filter = ("status",)
    search_fields = ("bed_number", "room__room_number")