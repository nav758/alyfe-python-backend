from rest_framework import serializers
from users.serializers import UsersSerializer
from .models import ChatMessage, MessageDeliveryStatus, ChatRoom


class ChatRoomSerializer(serializers.ModelSerializer):
    participants = UsersSerializer(many=True)
    
    class Meta:
        model = ChatRoom
        fields = '__all__'


class MessageSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = ChatMessage
        fields = '__all__'


class MessageDeliveryStatusSerializer(serializers.ModelSerializer):

    class Meta:
        model = MessageDeliveryStatus
        fields = '__all__'
        