from django.urls import path

from .views import (SendInvitationView,ValidateInvitationView,AcceptInvitationView)
from .views import SendResidentInvitationView
from .views import ValidateResidentInvitationView
from .views import AcceptResidentInvitationView

urlpatterns = [
    path("send/",SendInvitationView.as_view(),name="send-invitation"),
    path("validate/<uuid:token>/",ValidateInvitationView.as_view(),name="validate-invitation"),
    path("accept/<uuid:token>/",AcceptInvitationView.as_view(),name="accept-invitation"),
    path("residents/send/",SendResidentInvitationView.as_view(),name="send-resident-invitation"),
    path("residents/validate/<uuid:token>/",ValidateResidentInvitationView.as_view(),name="validate-resident-invitation"),
    path("residents/accept/<uuid:token>/", AcceptResidentInvitationView.as_view(),name="accept-resident-invitation"),
]