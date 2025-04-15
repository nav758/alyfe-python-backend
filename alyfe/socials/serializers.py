from rest_framework import serializers
from .models import *

class FamilyMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyMember
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('updated_at', None)
        data.pop('deleted_at', None)
        # data.pop('receiver_mail', None)
        data.pop('created_at',None)
        # data.pop('sender_id', None)

        return data

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Messages
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('updated_at', None)
        data.pop('deleted_at', None)
        data.pop('upon_passing', None)
        data.pop('notification_sent', None)
        return data

class MessageReceiversSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageReceivers
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('updated_at', None)
        data.pop('deleted_at', None)
        return data
    
class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notifications
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop('updated_at', None)
        data.pop('deleted_at', None)
        return data