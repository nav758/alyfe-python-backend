from rest_framework import serializers
from .models import SubscriptionPlans, Subscriptions

class SubscriptionPlansSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlans
        fields = ['id', 'plan_type', 'plan_price', 'plan_duration']


class SubscriptionsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscriptions
        fields = '__all__'