
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsResident
from .models import ResidentProfile
from .serializers import ResidentProfileSerializer
from django.shortcuts import get_object_or_404
from accounts.permissions import IsPGOwner
from properties.models import PGProperty
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from stays.models import Stay



class ResidentProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = ResidentProfileSerializer

    permission_classes = [
        IsAuthenticated,
        IsResident
    ]

    def get_object(self):
        return ResidentProfile.objects.get(
            user=self.request.user
        )



class PropertyResidentListView(generics.ListAPIView):

    serializer_class = ResidentProfileSerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def get_queryset(self):

        property_obj = get_object_or_404(
            PGProperty,
            id=self.kwargs["property_id"],
            owner=self.request.user,
            is_active=True
        )

        # By default, show residents currently staying in the PG.
        allowed_statuses = [
            Stay.Status.ACTIVE,
            Stay.Status.NOTICE_PERIOD
        ]

        status_filter = self.request.query_params.get("status")

        if status_filter:
            valid_statuses = [
                choice[0] for choice in Stay.Status.choices
            ]

            if status_filter not in valid_statuses:
                raise ValidationError({
                    "status": "Invalid stay status."
                })

            allowed_statuses = [status_filter]

        queryset = ResidentProfile.objects.filter(
            stays__property=property_obj,
            stays__status__in=allowed_statuses
        ).select_related(
            "user"
        ).distinct()

        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(user__full_name__icontains=search) |
                Q(user__email__icontains=search) |
                Q(user__phone__icontains=search)
            )

        return queryset.order_by("user__full_name")
    

