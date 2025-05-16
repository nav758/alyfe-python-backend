from django.urls import path
from .views import *

urlpatterns = [
    path('register/', UserRegisterView.as_view(), name='user-register'),
    path('login/', UserLoginView.as_view(), name='user-login'),
    path('logout/', UserLogoutView.as_view(), name='user-logout'),
    # path('<str:user_id>/', UserDetailView.as_view(), name='user-detail'),
    path('profile/', UserDetailView.as_view(), name='user-detail'),
    path('password/forgot/', PasswordForgot.as_view(), name="forgot password"),
    path('password/reset/', PasswordReset.as_view(), name="password reset"),
    path('password/change/', PasswordChange.as_view(), name="password change"),
    path('social-login/', SocialLoginView.as_view(), name="social login"),
    path('otp/verify/', VerifyOTPView.as_view(), name="otp verify"),
    path('otp/generate/', GenerateOTPView.as_view(), name="otp generate"),
    path('mobile/login/', MobileLoginView.as_view(), name="mobile login"),
    path('mobile/login/verify/', OTPVerificationForMobileLoginView.as_view(), name="mobile verify"),
    path('unverified-users/', UnverifyEmailAndPhone.as_view(), name="unverified users"),
    path('token/refresh/', RefreshAccessToken.as_view(), name="refresh token"),
    path('device-token/update/', DevicetokenUpdate.as_view(), name="device token update"),

    path('guardian/', GuardianView.as_view(), name="add guardians"),
    path('report/death/', ReportUserDeath.as_view(), name="report user death"),
    
]

