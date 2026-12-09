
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
from django.db.models import Prefetch
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Count, Q
from invitations.models import ResidentInvitation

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
            Stay.Status.RESERVED,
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
    



class OwnerResidentListView(generics.ListAPIView):
    serializer_class = ResidentProfileSerializer

    permission_classes = [IsAuthenticated,IsPGOwner]

    def get_queryset(self):
        owner = self.request.user

        allowed_statuses = [
            Stay.Status.RESERVED,
            Stay.Status.ACTIVE,
            Stay.Status.NOTICE_PERIOD
        ]

        status_filter = self.request.query_params.get("status")
        registered_status = "REGISTERED_NOT_ALLOCATED"

        valid_statuses = [
            choice[0] for choice in Stay.Status.choices
        ]

        if status_filter and status_filter not in valid_statuses + [registered_status]:
            raise ValidationError({
                "status": "Invalid resident status."
            })

        # Accepted invitations belonging to this owner.
        accepted_invitations = ResidentInvitation.objects.filter(
            property__owner=owner,
            property__is_active=True,
            status=ResidentInvitation.Status.ACCEPTED,
            accepted_by__isnull=False
        )

        # Optional property filter.
        property_id = self.request.query_params.get("property_id")

        if property_id:
            if not property_id.isdigit():
                raise ValidationError({
                    "property_id": "Invalid property ID."
                })

            property_obj = get_object_or_404(
                PGProperty,
                id=property_id,
                owner=owner,
                is_active=True
            )

            accepted_invitations = accepted_invitations.filter(
                property=property_obj
            )

        registered_user_ids = accepted_invitations.values_list(
            "accepted_by_id",
            flat=True
        )

        # Stay records belonging to this owner.
        stay_queryset = Stay.objects.filter(
            property__owner=owner,
            property__is_active=True
        ).select_related(
            "property",
            "bed__room"
        ).order_by(
            "-move_in_date",
            "-id"
        )

        if property_id:
            stay_queryset = stay_queryset.filter(
                property_id=property_id
            )

        # Filter by the requested status.
        if status_filter == registered_status:
            queryset = ResidentProfile.objects.filter(
                user_id__in=registered_user_ids,
                stays__isnull=True
            )

        elif status_filter:
            queryset = ResidentProfile.objects.filter(
                stays__in=stay_queryset.filter(
                    status=status_filter
                )
            )

        else:
            # Show current residents plus registered residents
            # who have not yet been allocated a bed.
            stay_queryset = stay_queryset.filter(
                status__in=allowed_statuses
            )

            queryset = ResidentProfile.objects.filter(
                Q(stays__in=stay_queryset) |
                Q(
                    user_id__in=registered_user_ids,
                    stays__isnull=True
                )
            )

        # Search by resident name, email or phone.
        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(user__full_name__icontains=search) |
                Q(user__email__icontains=search) |
                Q(user__phone__icontains=search)
            )

        return queryset.select_related(
            "user"
        ).prefetch_related(
            Prefetch(
                "stays",
                queryset=stay_queryset,
                to_attr="owner_filtered_stays"
            )
        ).distinct().order_by(
            "user__full_name"
        )
        
class OwnerResidentSummaryView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def get(self, request):
        owner = request.user

        # Get all stays belonging to this owner.
        stays = Stay.objects.filter(
            property__owner=owner,
            property__is_active=True
        )

        # Get accepted invitations belonging to this owner.
        accepted_invitations = ResidentInvitation.objects.filter(
            property__owner=owner,
            property__is_active=True,
            status=ResidentInvitation.Status.ACCEPTED,
            accepted_by__isnull=False
        )

        # Optional property filter.
        property_id = request.query_params.get("property_id")

        if property_id:
            if not property_id.isdigit():
                raise ValidationError({
                    "property_id": "Invalid property ID."
                })

            property_obj = get_object_or_404(
                PGProperty,
                id=property_id,
                owner=owner,
                is_active=True
            )

            stays = stays.filter(property=property_obj)

            accepted_invitations = accepted_invitations.filter(
                property=property_obj
            )

        # Resident user IDs from accepted invitations.
        registered_user_ids = accepted_invitations.values_list(
            "accepted_by_id",
            flat=True
        )

        # Residents who accepted invitations but have no Stay.
        registered_not_allocated = ResidentProfile.objects.filter(
            user_id__in=registered_user_ids,
            stays__isnull=True
        ).distinct()

        # Count unique residents across accepted invitations
        # and actual stays.
        total_residents = ResidentProfile.objects.filter(
            Q(user_id__in=registered_user_ids) |
            Q(stays__in=stays)
        ).distinct().count()

        # Calculate Stay-based counts.
        stay_summary = stays.aggregate(
            active=Count(
                "resident_id",
                filter=Q(status=Stay.Status.ACTIVE),
                distinct=True
            ),
            notice_period=Count(
                "resident_id",
                filter=Q(status=Stay.Status.NOTICE_PERIOD),
                distinct=True
            ),
            reserved=Count(
                "resident_id",
                filter=Q(status=Stay.Status.RESERVED),
                distinct=True
            ),
            completed=Count(
                "resident_id",
                filter=Q(status=Stay.Status.COMPLETED),
                distinct=True
            ),
            cancelled=Count(
                "resident_id",
                filter=Q(status=Stay.Status.CANCELLED),
                distinct=True
            )
        )

        currently_staying = stay_summary["active"]

        return Response({
            "total_residents": total_residents,
            "currently_staying": currently_staying,
            "active": stay_summary["active"],
            "notice_period": stay_summary["notice_period"],
            "reserved": stay_summary["reserved"],
            "completed": stay_summary["completed"],
            "cancelled": stay_summary["cancelled"],
            "registered_not_allocated": registered_not_allocated.count()
        })

   

