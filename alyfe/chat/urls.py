from django.urls import path
from .views import *
from .views import ChatRoomView, MessageView, UserProfileView

urlpatterns = [
    path('conversation/', ChatRoomView.as_view(), name='conversation'),
    path('message/', MessageView.as_view(), name='message'),
    path('profile/', UserProfileView.as_view(), name='user profile'),
    path('members/', ChatMembersView.as_view(), name='user profile'),
]
