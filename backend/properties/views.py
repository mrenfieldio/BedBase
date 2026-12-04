from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import PGProperty
from accounts.permissions import IsPGOwner
from .serializers import (PGPropertySerializer,PropertyBillingSettingsSerializer,)



class PropertyListCreateView(generics.ListCreateAPIView):

    serializer_class = PGPropertySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def get_queryset(self):
        return PGProperty.objects.filter(
            owner=self.request.user,
            is_active=True
        ).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class PropertyDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = PGPropertySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def get_queryset(self):
        return PGProperty.objects.filter(
            owner=self.request.user,
            is_active=True
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        



class PropertyListCreateView(generics.ListCreateAPIView):

    serializer_class = PGPropertySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def get_queryset(self):
        return PGProperty.objects.filter(
            owner=self.request.user,
            is_active=True
        ).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class PropertyDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = PGPropertySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def get_queryset(self):
        return PGProperty.objects.filter(
            owner=self.request.user,
            is_active=True
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class PropertyBillingSettingsView(generics.RetrieveUpdateAPIView):

    serializer_class = PropertyBillingSettingsSerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return PGProperty.objects.filter(
            owner=self.request.user,
            is_active=True
        )
