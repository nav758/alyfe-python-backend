from django.urls import path
from .views import *


urlpatterns = [
    path('plans/', FetchPlanAPIView.as_view(), name='fetch_plan'),
    path('initiate/', InitiateSubscriptionAPIView.as_view(), name='initiate_subscription'),
    path('update/', UpdateSubscriptionAPIView.as_view(), name='update_subscription'),
    path('cancel/', CancelSubscriptionAPIView.as_view(), name='cancel_subscription'),
    path('webhook/', SubscriptionWebhookAPIView.as_view(), name='subscription_webhook'),
    path('details/', GetSubscriptionDetailsAPIView.as_view(), name='subscription_details')
]