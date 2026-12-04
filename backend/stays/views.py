
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from accounts.permissions import IsPGOwner, IsResident
from .models import Stay
from .serializers import StayCreateSerializer, StaySerializer
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from .services import check_in_stay, check_out_stay
from rest_framework import serializers  
from .services import put_stay_on_notice


class StayListCreateView(generics.ListCreateAPIView):

    permission_classes = [IsAuthenticated, IsPGOwner]

    def get_queryset(self):
        return Stay.objects.filter(
            property__owner=self.request.user
        ).select_related(
            "resident__user",
            "property",
            "bed__room"
        ).order_by("-created_at")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return StayCreateSerializer

        return StaySerializer

    def create(self, request, *args, **kwargs):

        input_serializer = self.get_serializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        stay = input_serializer.save()

        output_serializer = StaySerializer(stay)

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED
        )


class StayDetailView(generics.RetrieveAPIView):

    serializer_class = StaySerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def get_queryset(self):
        return Stay.objects.filter(
            property__owner=self.request.user
        ).select_related(
            "resident__user",
            "property",
            "bed__room"
        )


class StayCheckInView(APIView):

    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request, pk):

        stay = check_in_stay(
            stay_id=pk,
            owner=request.user
        )

        return Response(
            {
                "message": "Resident checked in successfully.",
                "stay": StaySerializer(stay).data
            },
            status=status.HTTP_200_OK
        )


class StayCheckOutView(APIView):

    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request, pk):

        actual_move_out_date = request.data.get(
            "actual_move_out_date"
        )

        serializer = serializers.DateField(
            required=False,
            allow_null=True
        )

        try:
            checkout_date = serializer.run_validation(
                actual_move_out_date
            )
        except Exception as error:
            raise ValidationError({
                "actual_move_out_date": str(error)
            })

        stay = check_out_stay(
            stay_id=pk,
            owner=request.user,
            actual_move_out_date=checkout_date
        )

        return Response(
            {
                "message": "Resident checked out successfully.",
                "stay": StaySerializer(stay).data
            },
            status=status.HTTP_200_OK
        )
        

class StayNoticePeriodView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def post(self, request, pk):

        date_serializer = serializers.DateField()

        expected_move_out_date = date_serializer.run_validation(
            request.data.get("expected_move_out_date")
        )

        stay = put_stay_on_notice(
            stay_id=pk,
            owner=request.user,
            expected_move_out_date=expected_move_out_date
        )

        return Response(
            {
                "message": "Resident notice period started successfully.",
                "stay": StaySerializer(stay).data
            },
            status=status.HTTP_200_OK
        )


class ResidentStayHistoryView(generics.ListAPIView):

    serializer_class = StaySerializer

    permission_classes = [
        IsAuthenticated,
        IsResident
    ]

    def get_queryset(self):

        return Stay.objects.filter(
            resident__user=self.request.user
        ).select_related(
            "resident__user",
            "property",
            "bed__room"
        ).order_by("-move_in_date")

