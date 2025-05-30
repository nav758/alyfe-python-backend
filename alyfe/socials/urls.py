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
    path('notifications-count/', NotificationBatchView.as_view()),
    path('push/', push.as_view()),
    
    path('invite-member/action/', MemberInviteActionView.as_view(), name='family-invite-action'),
    path('family-member/detail/', FamilyMemberDetailView.as_view(), name='family-member-detail'),
    path('family-member/relation/update/', UpdateRelationView.as_view(), name='update-family-relation'),
    # path('family-member/requests/', FetchFamilyMemberRequestView.as_view(), name='family-requests'),
    path('fetch-inviters/', fetchInvitersView.as_view(), name='fetch-inviters'),
    path('received-messages/', ReceivedMessagesView.as_view(), name='received-messages'),
    path('sent-messages/', SentMessagesView.as_view(), name='sent-messages'),
    path('all-messages/', AllMessagesView.as_view(), name='all-messages'),
    path('test-message/', TestMessageView.as_view(), name='test-message'),
]
