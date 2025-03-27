from django.db import models
from users.models import User
from django.utils import timezone
import uuid
class PlanType(models.TextChoices):
    MONTHLY = 'monthly', 'Monthly'
    YEARLY = 'yearly', 'Yearly'
    
class SubscriptionStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    EXPIRED = 'expired', 'Expired'
    CANCELLED = 'cancelled', 'CANCELLED' 
    PENDING = 'pending', 'Pending'
    
class OsType(models.TextChoices):
    ANDROID = 'android', 'Android'
    IOS = 'ios', 'IOS'


class SubscriptionPlans(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan_type = models.CharField(max_length=50, choices=PlanType.choices)
    plan_price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10 , default='USD') 
    product_identifier = models.CharField(max_length=255 , null=True, blank=True)
    os = models.CharField(max_length=50 , choices=OsType.choices, default=OsType.IOS)
    plan_duration = models.IntegerField()  # Duration in days
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'subscription_plans'

    def __str__(self):
        return f"{self.plan_type} - ${self.plan_price}"


class Subscriptions(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(SubscriptionPlans, on_delete=models.CASCADE, related_name='subscriptions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    receipt_data = models.TextField(null=True, blank=True)  
    transaction_id = models.CharField(max_length=255, null=True, blank=True)
    original_transaction_id = models.CharField(max_length=255, null=True, blank=True)
    product_identifier = models.CharField(max_length=255, null=True, blank=True)  
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  
    currency = models.CharField(max_length=10, null=True, blank=True )  
    os = models.CharField(max_length=50, null=True, blank=True , choices=OsType.choices)  
    start_date = models.DateTimeField( null=True ,blank =True)
    end_date = models.DateTimeField(null=True ,blank =True)
    plan_name = models.CharField(max_length=200, null=True, blank=True)
    plan_duration = models.CharField(max_length=20, null=True, blank=True)
    user_uuid = models.CharField(max_length=500, null=True ,blank =True)
    status = models.CharField(max_length=20, choices=SubscriptionStatus.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'subscriptions'

    def __str__(self):
        return f"Subscription {self.id} for {self.user.username}"
    
class WebhookLog(models.Model):
    logs = models.JSONField()
    user_uuid = models.CharField(max_length=500, null=True , blank=True)
    device_type = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'webhook_logs'
        