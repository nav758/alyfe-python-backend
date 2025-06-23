from django.urls import path
from .views import *


urlpatterns = [
    path('dashbord/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('total-users-month-wise/', TotalUsersMonthWise.as_view(), name='total-users'),
    path('user/list/', UsersDetailslogView.as_view(), name='users-logs'),
    path('user/', UserDetailViewBYUserId.as_view(), name='user-detail'),
    path('user/status/', UserDetailViewBYUserId.as_view(), name='user-status-update'),
    path('user/Delete/', UserDetailViewBYUserId.as_view(), name='user-delete'),
    path('change-password/', ResetPasswordByOldPasswordView.as_view(), name='change-password'),
    # path('user/delete/', UserDeleteView.as_view(), name='user-delete'),
    path('messages/list/', MessagelogView.as_view(), name='message-list'),
    path('receiver/list/', MessagesharedView.as_view(), name='receiver-list'),
    path('message/', MessageDetailView.as_view(), name='message-detail'),
    path('payment/list/',PaymentsLogView.as_view(),name="payment-list" )
]