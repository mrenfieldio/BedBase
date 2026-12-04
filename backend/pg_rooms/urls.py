
from django.urls import path

from .views import (
    RoomListCreateView,
    RoomDetailView,
    BedListCreateView,
    BedDetailView,
)

urlpatterns = [
    path("rooms/", RoomListCreateView.as_view(), name="room-list-create"),
    path("rooms/<int:pk>/", RoomDetailView.as_view(), name="room-detail"),

    path("beds/", BedListCreateView.as_view(), name="bed-list-create"),
    path("beds/<int:pk>/", BedDetailView.as_view(), name="bed-detail"),
]
