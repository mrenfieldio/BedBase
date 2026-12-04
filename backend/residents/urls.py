from django.urls import path
from .views import PropertyResidentListView, ResidentProfileView

urlpatterns = [
    path("me/", ResidentProfileView.as_view(), name="resident-profile"),
    path("properties/<int:property_id>/",PropertyResidentListView.as_view(),name="property-residents"),
]