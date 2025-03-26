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
from django.utils.timezone import make_aware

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
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        currency = data.get("currency", None)
        os = data.get("os", None)
        user_uuid = data.get("user_id")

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
                    "start_date": start_date,
                    "end_date": end_date,
                    "status": SubscriptionStatus.PENDING,
                    "user_uuid": user_uuid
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
                subscription.start_date = start_date
                subscription.end_date = end_date
                subscription.user_uuid = user_uuid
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
            # Get the logged-in user
            user = request.cur_user
            data = request.data

            # Fetch the user's subscription
            try:
                subscription = Subscriptions.objects.get(user_id=user.id)
            except Subscriptions.DoesNotExist:
                return json_response(
                    message="Subscription not found",
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    error="Subscription not found",
                )

            # Validate and update subscription fields
            subscription.receipt_data = data.get("receipt_data", subscription.receipt_data)
            subscription.transaction_id = data.get("transaction_id", subscription.transaction_id)
            subscription.original_transaction_id = data.get("original_transaction_id", subscription.original_transaction_id)
            subscription.product_identifier = data.get("product_identifier", subscription.product_identifier)
            subscription.price = data.get("price", subscription.price)
            subscription.currency = data.get("currency", subscription.currency)
            subscription.os = data.get("os", subscription.os)
            subscription.status = data.get("status", subscription.status,SubscriptionStatus.ACTIVE)
            subscription.user_uuid = data.get("user_uuid",subscription.user_uuid)

            # Validate and update start_date and end_date
            start_date = data.get("start_date")
            end_date = data.get("end_date")
            if start_date:
                try:
                    subscription.start_date = make_aware(datetime.fromisoformat(start_date))
                except ValueError:
                    return json_response(
                        message="Invalid start_date format. Expected ISO 8601 format (YYYY-MM-DDTHH:MM:SS).",
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        error="Invalid start_date format",
                    )
            if end_date:
                try:
                    subscription.end_date = make_aware(datetime.fromisoformat(end_date))
                except ValueError:
                    return json_response(
                        message="Invalid end_date format. Expected ISO 8601 format (YYYY-MM-DDTHH:MM:SS).",
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        error="Invalid end_date format",
                    )

            # Save the updated subscription
            subscription.save()

            # Serialize the updated subscription
            serializer = SubscriptionsSerializer(subscription)
            return json_response(
                result=serializer.data,
                message="Subscription updated successfully",
                status_code=status.HTTP_200_OK,
                success=True,
            )

        except Exception as e:
            # Handle unexpected errors
            return json_response(
                message="Error updating subscription",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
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
            status_value = signed_payload['data']['status']

            # Extract transaction details
            transaction_data = {
                'subscription_group_identifier': signed_transaction_info['subscriptionGroupIdentifier'],
                'original_transaction_id': signed_transaction_info['originalTransactionId'],
                'expires_date': signed_transaction_info['expiresDate'],
                'purchase_date': signed_transaction_info['purchaseDate'],
                'price': signed_transaction_info['price'],
                'user_uuid': signed_transaction_info.get('appAccountToken')
            }

            

            # Save webhook logs
            WebhookLog.objects.create(
                logs=request_data,
                user_uuid = 'user_uuid',
                device_type='ios'
            )

            # Find subscription
            try:
                subscription = Subscriptions.objects.get(
                    user_uuid = signed_transaction_info.get('appAccountToken'),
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
            if status_value == SubscriptionStatus.ACTIVE: 
                subscription_updates = self.handle_active_subscription(
                    transaction_data['expires_date'],
                    transaction_data['purchase_date'],
                    transaction_data['price'],
                )
            elif status_value == SubscriptionStatus.EXPIRED: 
                subscription_updates['status'] = SubscriptionStatus.EXPIRED
                self.handle_expired_subscription(user, 'ios')
            elif status_value == SubscriptionStatus.CANCELLED: 
                subscription_updates['deleted_at'] = datetime.now()
                subscription_updates['status'] = SubscriptionStatus.CANCELLED

            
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
            try:
                subscription = Subscriptions.objects.get(user_id=user.id)
            except Subscriptions.DoesNotExist:
                return json_response(
                    message="No subscriptions found for the user",
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    error="No subscriptions found"
                )

            # Construct the result data
            result_data = {
                "id": str(subscription.id),
                "product_identifier": subscription.product_identifier,
                "price": str(subscription.price),
                "currency": subscription.currency,
                "os": subscription.os,
                "start_date": subscription.start_date.strftime("%Y-%m-%d %H:%M:%S"),
                "end_date": subscription.end_date.strftime("%Y-%m-%d %H:%M:%S"),
                "status": subscription.status,
            }

            return json_response(
                result=result_data,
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
