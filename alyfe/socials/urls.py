from django.urls import path
from .views import *

urlpatterns = [
    path('invite-member/', InviteMemberView.as_view()),
    path('members/', MemberView.as_view()),
    path('message/', MessageView.as_view()),
    path('message/<str:id>/', MessageViewById.as_view()),
    path('message-me/', MessageForMeView.as_view()),
    path('messsage-receiver/', MessageReceiverView.as_view()),
    path('messsage-receiver/<str:id>/', MessageReceiverByIdView.as_view()),

]
