from rest_framework.views import APIView
from utils.utilities import json_response
from rest_framework import status
from users.models import *
from .models import *
from .serializers import SubscriptionPlansSerializer, SubscriptionsSerializer
from django.utils import timezone
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication
import jwt
from datetime import datetime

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
        receipt_data = data.get("receipt_data", None)
        transaction_id = data.get("transaction_id", None)
        original_transaction_id = data.get("original_transaction_id", None)
        product_identifier = data.get("product_identifier", None)
        price = data.get("price", None)
        currency = data.get("currency", None)
        os = data.get("os", None)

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
                    "product_identifier": product_identifier,
                    "price": price,
                    "currency": currency,
                    "os": os,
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
                subscription.product_identifier = product_identifier
                subscription.price = price
                subscription.currency = currency
                subscription.os = os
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
            subscription.receipt_data = data.get("receipt_data", subscription.receipt_data)
            subscription.transaction_id = data.get("transaction_id", subscription.transaction_id)
            subscription.original_transaction_id = data.get("original_transaction_id", subscription.original_transaction_id)
            subscription.product_identifier = data.get("product_identifier", subscription.product_identifier)
            subscription.price = data.get("price", subscription.price)
            subscription.currency = data.get("currency", subscription.currency)
            subscription.os = data.get("os", subscription.os)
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

    def post(self, request, *args, **kwargs):
        try:
            # Parse request data
            request_data = request.data

            # Decode the signed payload
            signed_payload = jwt.decode(
                request_data['signedPayload'],
                options={"verify_signature": False}
            )

            # Extract data fields
            signed_transaction_info = jwt.decode(
                signed_payload['data']['signedTransactionInfo'],
                options={"verify_signature": False}
            )
            status = signed_payload['data']['status']

            # Extract transaction details
            transaction_data = {
                'subscription_group_identifier': signed_transaction_info['subscriptionGroupIdentifier'],
                'original_transaction_id': signed_transaction_info['originalTransactionId'],
                'expires_date': signed_transaction_info['expiresDate'],
                'purchase_date': signed_transaction_info['purchaseDate'],
                'price': signed_transaction_info['price'],
                'user_id': signed_transaction_info.get('appAccountToken')
            }

            # Save webhook logs
            WebhookLog.objects.create(
                logs=request_data,
                user_id=transaction_data['user_id'],
                device_type='ios'
            )

            # Find user
            try:
                user = User.objects.get(id=transaction_data['user_id'])
            except User.DoesNotExist:
                return json_response(
                    message="User not found",
                    status_code=status.HTTP_404_USER_NOT_FOUND,
                    success=False,
                    error="User not found"
                )

            # Find subscription
            try:
                subscription = Subscriptions.objects.get(
                    user=user,
                    product_identifier=transaction_data['subscription_group_identifier'],
                    original_transaction_id=transaction_data['original_transaction_id']
                )
            except Subscriptions.DoesNotExist:
                return json_response(
                    message="Subscription not found",
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    error="Subscription not found"
                )

            # Handle different statuses
            subscription_updates = {}
            if status == SubscriptionStatus.ACTIVE:  # Active
                subscription_updates = self.handle_active_subscription(
                    transaction_data['expires_date'],
                    transaction_data['purchase_date'],
                    transaction_data['price'],
                )
            elif status == SubscriptionStatus.EXPIRED:  # Expired
                subscription_updates['status'] = SubscriptionStatus.EXPIRED
                self.handle_expired_subscription(user, 'ios')
            elif status == SubscriptionStatus.CANCELLED:  # Cancelled
                subscription_updates['deleted_at'] = datetime.now()
                subscription_updates['status'] = SubscriptionStatus.CANCELLED

            # Update subscription
            Subscriptions.objects.filter(id=subscription.id).update(**subscription_updates)

            return json_response(
                message="Subscription updated successfully",
                status_code=status.HTTP_200_OK,
                success=True
            )

        except Exception as e:
            return json_response(
                message="Error processing webhook",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                error=str(e)
            )

    def handle_active_subscription(self, expires_date, purchase_date, price):
        """Handle active subscription logic"""
        return {
            'end_date': expires_date,
            'start_date': purchase_date,
            'price': price,
            'status': SubscriptionStatus.ACTIVE
        }

    def handle_expired_subscription(self, user, device_type):
        """Handle expired subscription logic"""
        # Implement your expiration logic here
        pass

class GetSubscriptionDetailsAPIView(APIView):
    authentication_classes = [TokenAuthentication]

    def get(self, request):
        try:
            # Get the logged-in user
            user = request.cur_user

            # Fetch the user's subscription details
            subscriptions = Subscriptions.objects.filter(user_id=user.id)

            # Check if the user has any subscriptions
            if not subscriptions.exists():
                return json_response(
                    message="No subscriptions found for the user",
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    error="No subscriptions found"
                )

            # Serialize the subscription details
            serializer = SubscriptionsSerializer(subscriptions, many=True)
            return json_response(
                result=serializer.data,
                message="Subscription details fetched successfully",
                status_code=status.HTTP_200_OK,
                success=True
            )

        except Exception as e:
            return json_response(
                message="Error fetching subscription details",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                error=str(e)
            )
