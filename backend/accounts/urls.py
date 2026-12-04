from django.urls import path
from .views import GoogleAuthenticationView, LogoutView, OwnerRegistrationView, CurrentUserView, SendOTPView, VerifyOTPView

urlpatterns = [
    path( "register/", OwnerRegistrationView.as_view(),name="owner-register"),
    path( "me/",CurrentUserView.as_view(), name="current-user"),
    path("logout/", LogoutView.as_view()),
    path("send-otp/", SendOTPView.as_view(), name="send-otp"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify-otp"),
    path("google/",GoogleAuthenticationView.as_view(),name="google-auth"),
]