
from django.urls import path
from .views import (PropertyListCreateView,PropertyDetailView,PropertyBillingSettingsView,)

urlpatterns = [
    path("",PropertyListCreateView.as_view(),name="property-list-create"),
    path("<int:pk>/billing-settings/",PropertyBillingSettingsView.as_view(),name="property-billing-settings"),
    path( "<int:pk>/",PropertyDetailView.as_view(),name="property-detail"),
]
