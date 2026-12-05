
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import PGProperty
from .serializers import (
    PGPropertySerializer,
    PropertyBillingSettingsSerializer,
)
from accounts.permissions import IsPGOwner


class PropertyListCreateView(generics.ListCreateAPIView):

    serializer_class = PGPropertySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def get_queryset(self):
        queryset = PGProperty.objects.filter(
            owner=self.request.user
        )

        include_inactive = (
            self.request.query_params.get("include_inactive", "false").lower()
        )

        status_filter = self.request.query_params.get("status", "all").lower()

        if include_inactive not in ["true", "false"]:
            raise ValidationError({
                "include_inactive": "Use true or false."
            })

        if status_filter not in ["all", "active", "inactive"]:
            raise ValidationError({
                "status": "Use all, active, or inactive."
            })

        # Preserve the existing default behavior.
        if include_inactive != "true":
            queryset = queryset.filter(is_active=True)

        if status_filter == "active":
            queryset = queryset.filter(is_active=True)

        elif status_filter == "inactive":
            queryset = queryset.filter(is_active=False)

        return queryset.order_by("-created_at")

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
            is_active=True,
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])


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
            is_active=True,
        )
    
class PropertyReactivateView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner,
    ]

    def patch(self, request, pk):

        # Find the property belonging to the authenticated owner.
        property_instance = PGProperty.objects.filter(
            owner=request.user,
            pk=pk,
        ).first()

        if property_instance is None:
            return Response(
                {"detail": "Property not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Prevent unnecessary reactivation.
        if property_instance.is_active:
            return Response(
                {"detail": "This property is already active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Reactivate the property.
        property_instance.is_active = True

        property_instance.save(
            update_fields=["is_active", "updated_at"]
        )

        serializer = PGPropertySerializer(property_instance)

        return Response(
            {
                "message": "Property reactivated successfully.",
                "property": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

