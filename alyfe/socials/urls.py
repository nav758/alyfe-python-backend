from django.urls import path
from .views import *

urlpatterns = [
    path('invite-member/', InviteMemberView.as_view()),
    path('members/', MemberView.as_view()),
    path('members/<str:id>/', MemberByIdView.as_view()),
    path('message/', MessageView.as_view()),
    path('message/<str:id>/', MessageViewById.as_view()),
    path('message-for-me/', MessageForMeView.as_view()),
    path('message-for-me/<str:id>/', MessageForMeByIdView.as_view()),
    path('add-receiver/', MessageReceiverView.as_view()),
    path('remove-receiver/<str:id>/', MessageReceiverByIdView.as_view()),
    path('notifications/', NotificationView.as_view()),
    path('push/', push.as_view()),

]
