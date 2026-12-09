from django.urls import path

from .views import (
    ResidentStayHistoryView,
    StayListCreateView,
    StayDetailView,
    StayCheckInView,
    StayCheckOutView,
    StayCancelView,
    ResidentStayNoticeSubmitView,
    OwnerStayNoticeListView,
    OwnerStayNoticeApproveView,
    OwnerStayNoticeRejectView,
    OwnerEarlyReleaseView,
    OwnerNoticeRentWaiverView,
)

urlpatterns = [
    path("", StayListCreateView.as_view(), name="stay-list-create"),
    path("my-history/",ResidentStayHistoryView.as_view(),name="resident-stay-history"),
    path("notices/",OwnerStayNoticeListView.as_view(),name="owner-stay-notice-list"),
    path("notices/<int:pk>/approve/",OwnerStayNoticeApproveView.as_view(),name="stay-notice-approve"),
    path("notices/<int:pk>/reject/",OwnerStayNoticeRejectView.as_view(),name="stay-notice-reject"),
    path("<int:pk>/", StayDetailView.as_view(), name="stay-detail"),
    path("<int:pk>/check-in/",StayCheckInView.as_view(),name="stay-check-in"),
    path("<int:pk>/check-out/",StayCheckOutView.as_view(),name="stay-check-out"),
    path("<int:pk>/notice/",ResidentStayNoticeSubmitView.as_view(),name="resident-stay-notice-submit"),
    path("notices/<int:pk>/early-release/",OwnerEarlyReleaseView.as_view(),name="stay-notice-early-release"),
    path("notices/<int:pk>/waive-rent/",OwnerNoticeRentWaiverView.as_view(),name="stay-notice-waive-rent"),
    path("<int:pk>/cancel/",StayCancelView.as_view(),name="stay-cancel"),
]