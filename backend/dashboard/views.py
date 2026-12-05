
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsPGOwner

from dashboard.serializers import (
    OwnerDashboardQuerySerializer,
    OwnerDashboardSummarySerializer,
)

from dashboard.services.owner_dashboard import (
    get_owner_dashboard_summary,
)


class OwnerDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get(self, request):
        query_serializer = OwnerDashboardQuerySerializer(
            data=request.query_params
        )

        query_serializer.is_valid(raise_exception=True)

        filters = query_serializer.validated_data

        summary = get_owner_dashboard_summary(
            owner=request.user,
            property_id=filters.get("property_id"),
            month=filters.get("month"),
        )

        response_serializer = OwnerDashboardSummarySerializer(
            summary
        )

        return Response({
            "summary": response_serializer.data,
        })
