from rest_framework.views import APIView
from utils.utilities import json_response
from rest_framework import status
from users.models import *
from .models import *
from .serializers import SubscriptionPlansSerializer, SubscriptionsSerializer
from django.utils import timezone
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication


class FetchPlanAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    def get(self, request):
        try:
            print("user", request.cur_user)
            plan = SubscriptionPlans.objects.all()
            serializer = SubscriptionPlansSerializer(plan, many=True)
            return json_response(
                result=serializer.data,
                message="Plan details fetched successfully",
                status_code=status.HTTP_200_OK,
                success=True,
            )
        except SubscriptionPlans.DoesNotExist:
            return json_response(
                message="Plan not found",
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                error="Plan not found",
            )


class InitiateSubscriptionAPIView(APIView):
    authentication_classes = [TokenAuthentication]

    def post(self, request):
        user = request.cur_user
        data = request.data
        plan_id = data.get("plan_id")
        receipt_data = data.get("receipt_data",None)
        transaction_id = data.get("transaction_id",None)
        original_transaction_id = data.get("original_transaction_id",None)

        if not plan_id:
            return json_response(
                message="Plan ID is required",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error="Plan ID is missing",
            )

        try:
            plan = SubscriptionPlans.objects.get(id=plan_id)

            subscription, created = Subscriptions.objects.get_or_create(
                user_id=user.id,
                defaults={
                    "plan": plan,
                    "receipt_data": receipt_data,
                    "transaction_id": transaction_id,
                    "original_transaction_id": original_transaction_id,
                    "start_date": timezone.now(),
                    "end_date": timezone.now() + timezone.timedelta(days=plan.plan_duration),
                    "status": SubscriptionStatus.PENDING,
                },
            )

            if not created:
                if subscription.status == SubscriptionStatus.ACTIVE:
                    return json_response(
                        message="User already has an active subscription",
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        error="User already has an active subscription",
                    )

                # Update existing subscription
                subscription.plan = plan
                subscription.receipt_data = receipt_data 
                subscription.transaction_id = transaction_id 
                subscription.original_transaction_id = original_transaction_id  
                subscription.start_date = timezone.now()
                subscription.end_date = timezone.now() + timezone.timedelta(days=plan.plan_duration)
                subscription.status = SubscriptionStatus.PENDING
                subscription.save()

            serializer = SubscriptionsSerializer(subscription)
            return json_response(
                result=serializer.data,
                message="Subscription initiated successfully",
                status_code=status.HTTP_201_CREATED,
                success=True,
            )

        except SubscriptionPlans.DoesNotExist:
            return json_response(
                message="Plan not found",
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                error="Plan not found",
            )
        except Exception as e:
            return json_response(
                message="Error initiating subscription",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error=str(e),
            )

class UpdateSubscriptionAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    def put(self, request):
        try:
            user = request.cur_user
            data = request.data
            subscription = Subscriptions.objects.get(user_id=user.id)
            
            # Update subscription fields
            subscription.receipt_data = data.get(
                "receipt_data", subscription.receipt_data
            )
            subscription.transaction_id = data.get(
                "transaction_id", subscription.transaction_id
            )
            subscription.original_transaction_id = data.get(
                "original_transaction_id", subscription.original_transaction_id
            )
            subscription.status = data.get("status", subscription.status)
            subscription.save()
            
            serializer = SubscriptionsSerializer(subscription)
            return json_response(
                result=serializer.data,
                message="Subscription updated successfully",
                status_code=status.HTTP_200_OK,
                success=True,
            )
        except Subscriptions.DoesNotExist:
            return json_response(
                message="Subscription not found",
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                error="Subscription not found",
            )
        except Exception as e:
            return json_response(
                message="Error updating subscription",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error=str(e),
            )


class CancelSubscriptionAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    def put(self, request):
        try:
            user = request.cur_user
            subscription = Subscriptions.objects.get(user_id=user.id)
            subscription.status = SubscriptionStatus.CANCELLED
            subscription.save()
            return json_response(
                message="Subscription cancelled successfully",
                status_code=status.HTTP_200_OK,
                success=True,
            )
        except Subscriptions.DoesNotExist:
            return json_response(
                message="Subscription not found",
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                error="Subscription not found",
            )
        except Exception as e:
            return json_response(
                message="Error cancelling subscription",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error=str(e),
            )

class SubscriptionWebhookAPIView(APIView):
    def post(self, request):
        try:
            data = request.data
            print("data", data)
            
            subscription_id = data.get("subscription_id")
            subscription_status = data.get("status")

            subscription = Subscriptions.objects.get(id=subscription_id)
            subscription.status = subscription_status
            subscription.save()

            serializer = SubscriptionsSerializer(subscription)
            return json_response(
                result=serializer.data,
                message="Subscription updated successfully",
                status_code=status.HTTP_200_OK,
                success=True,
            )
        except Subscriptions.DoesNotExist:
            return json_response(
                message="Subscription not found",
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                error="Subscription not found",
            )
        except Exception as e:
            return json_response(
                message="Error updating subscription",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error=str(e),
            )
            
