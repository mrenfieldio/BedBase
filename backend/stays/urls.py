
from django.urls import path

from .views import ResidentStayHistoryView, StayListCreateView, StayDetailView, StayCheckInView, StayCheckOutView, StayNoticePeriodView

urlpatterns = [
    path("", StayListCreateView.as_view(), name="stay-list-create"),
    path("<int:pk>/", StayDetailView.as_view(), name="stay-detail"),
    path("<int:pk>/check-in/",StayCheckInView.as_view(),name="stay-check-in"),
    path("<int:pk>/check-out/",StayCheckOutView.as_view(),name="stay-check-out"),
    path("<int:pk>/notice/",StayNoticePeriodView.as_view(),name="stay-notice-period"),
    path("my-history/",ResidentStayHistoryView.as_view(),name="resident-stay-history"),
]


