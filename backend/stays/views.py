from rest_framework import generics, status, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from accounts.permissions import IsPGOwner, IsResident
from .models import Stay, StayNotice
from .serializers import (StayCreateSerializer,StaySerializer,StayNoticeSubmissionSerializer,StayNoticeRejectionSerializer, StayNoticeSerializer,EarlyReleaseSerializer,
NoticeRentWaiverSerializer,)
from .services import (
    check_in_stay,
    check_out_stay,
    cancel_reserved_stay,
    submit_stay_notice,
    approve_stay_notice,
    reject_stay_notice,
    approve_early_release,
    waive_notice_rent,
)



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
        

class ResidentStayNoticeSubmitView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsResident
    ]

    def post(self, request, pk):

        input_serializer = StayNoticeSubmissionSerializer(
            data=request.data
        )
        input_serializer.is_valid(raise_exception=True)

        notice = submit_stay_notice(
            stay_id=pk,
            resident_user=request.user,
            desired_move_out_date=input_serializer.validated_data.get(
                "desired_move_out_date"
            )
        )

        return Response(
            {
                "message": "Notice submitted successfully.",
                "notice": StayNoticeSerializer(notice).data
            },
            status=status.HTTP_201_CREATED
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


class OwnerStayNoticeListView(generics.ListAPIView):

    serializer_class = StayNoticeSerializer

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def get_queryset(self):

        queryset = StayNotice.objects.filter(
            stay__property__owner=self.request.user
        ).select_related(
            "stay",
            "stay__resident__user",
            "stay__property",
            "approved_by",
            "waived_by"
        ).order_by("-created_at")

        notice_status = self.request.query_params.get("status")

        if notice_status:
            queryset = queryset.filter(status=notice_status)

        return queryset
    
class OwnerStayNoticeApproveView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def post(self, request, pk):

        notice = approve_stay_notice(
            notice_id=pk,
            owner=request.user
        )

        return Response(
            {
                "message": "Notice approved successfully.",
                "notice": StayNoticeSerializer(notice).data
            },
            status=status.HTTP_200_OK
        )
        
class OwnerStayNoticeRejectView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def post(self, request, pk):

        input_serializer = StayNoticeRejectionSerializer(
            data=request.data
        )
        input_serializer.is_valid(raise_exception=True)

        notice = reject_stay_notice(
            notice_id=pk,
            owner=request.user,
            rejection_reason=input_serializer.validated_data[
                "rejection_reason"
            ]
        )

        return Response(
            {
                "message": "Notice rejected successfully.",
                "notice": StayNoticeSerializer(notice).data
            },
            status=status.HTTP_200_OK
        )
        
class OwnerEarlyReleaseView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def post(self, request, pk):

        input_serializer = EarlyReleaseSerializer(
            data=request.data
        )
        input_serializer.is_valid(raise_exception=True)

        notice = approve_early_release(
            notice_id=pk,
            owner=request.user,
            approved_release_date=input_serializer.validated_data[
                "approved_release_date"
            ],
            reason=input_serializer.validated_data["reason"]
        )

        return Response(
            {
                "message": "Early release approved successfully.",
                "notice": StayNoticeSerializer(notice).data
            },
            status=status.HTTP_200_OK
        )
        
class OwnerNoticeRentWaiverView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPGOwner
    ]

    def post(self, request, pk):

        input_serializer = NoticeRentWaiverSerializer(
            data=request.data
        )
        input_serializer.is_valid(raise_exception=True)

        notice = waive_notice_rent(
            notice_id=pk,
            owner=request.user,
            waived_amount=input_serializer.validated_data[
                "waived_amount"
            ],
            reason=input_serializer.validated_data["reason"]
        )

        return Response(
            {
                "message": "Notice rent waived successfully.",
                "notice": StayNoticeSerializer(notice).data
            },
            status=status.HTTP_200_OK
        )


class StayCancelView(APIView):

    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request, pk):

        stay = cancel_reserved_stay(
            stay_id=pk,
            owner=request.user
        )

        return Response(
            {
                "message": "Reservation cancelled successfully.",
                "stay": StaySerializer(stay).data
            },
            status=status.HTTP_200_OK
        )
