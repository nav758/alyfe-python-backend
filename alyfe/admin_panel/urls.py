from django.urls import path
from .views import *


urlpatterns = [
    path('dashbord/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('total-users-month-wise/', TotalUsersMonthWise.as_view(), name='total-users'),
    path('users-logs/', UsersDetailslogView.as_view(), name='users-logs'),
]