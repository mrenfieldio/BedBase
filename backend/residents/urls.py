from django.urls import path
from .views import (
    PropertyResidentListView,
    ResidentProfileView,
    OwnerResidentListView,
    OwnerResidentSummaryView,
)


urlpatterns = [
    path("", OwnerResidentListView.as_view(), name="owner-residents"),
    path("me/", ResidentProfileView.as_view(), name="resident-profile"),
    path("properties/<int:property_id>/",PropertyResidentListView.as_view(),name="property-residents"),
    path("summary/",OwnerResidentSummaryView.as_view(),name="owner-resident-summary"),
    
]