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
import pytz

class FetchPlanAPIView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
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
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]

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

            # Convert start_date and end_date to timezone-aware datetimes
            if start_date:
                start_date = make_aware(datetime.fromisoformat(start_date))
            if end_date:
                end_date = make_aware(datetime.fromisoformat(end_date))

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
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]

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
            subscription.status = data.get("status", subscription.status)
            subscription.user_uuid = data.get("user_uuid", subscription.user_uuid)
            subscription.plan_name = data.get("plan_name", subscription.plan_name)
            subscription.plan_duration = data.get("plan_duration", subscription.plan_duration)
            subscription.start_date = data.get("start_date")
            subscription.end_date = data.get("end_date")
            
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
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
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
            if not request_data.get("signedPayload"):
                return json_response(
                    message="Missing signedPayload in request",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    error="Invalid payload",
                )
            print("request_data", request_data)

            # Decode the signed payload
            signed_payload = jwt.decode(
                request_data['signedPayload'],
                options={"verify_signature": False}
            )

            # Validate required fields in signed payload
            if 'data' not in signed_payload or 'signedTransactionInfo' not in signed_payload['data']:
                return json_response(
                    message="Invalid signedPayload structure",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    error="Missing required fields in signedPayload",
                )

            # Decode the signed transaction info
            signed_transaction_info = jwt.decode(
                signed_payload['data']['signedTransactionInfo'],
                options={"verify_signature": False}
            )

            # Validate required fields in signed transaction info
            required_fields = [
                'subscriptionGroupIdentifier', 'originalTransactionId',
                'expiresDate', 'purchaseDate', 'price', 'appAccountToken'
            ]
            for field in required_fields:
                if field not in signed_transaction_info:
                    return json_response(
                        message=f"Missing field {field} in signedTransactionInfo",
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        error=f"Missing field {field}",
                    )

            # Extract transaction details
            transaction_data = {
                'subscription_group_identifier': signed_transaction_info['subscriptionGroupIdentifier'],
                'original_transaction_id': signed_transaction_info['originalTransactionId'],
                'expires_date': signed_transaction_info['expiresDate'],
                'purchase_date': signed_transaction_info['purchaseDate'],
                'price': signed_transaction_info['price'],
                'user_uuid': signed_transaction_info.get('appAccountToken')
            }

            # Log the transaction data for debugging
            print("Transaction Data:", transaction_data)

            # Save webhook logs
            WebhookLog.objects.create(
                logs=request_data,
                user_uuid=transaction_data['user_uuid'],
                device_type='ios'
            )

            # Process the subscription based on the status
            status_value = signed_payload['data']['status']
            try:
                try:
                    subscription = Subscriptions.objects.get(
                        user_id=transaction_data['user_uuid'],
                    )
                except Subscriptions.DoesNotExist:
                    return json_response(
                        message="Subscription not found",
                        status_code=status.HTTP_404_NOT_FOUND,
                        success=False,
                        error="Subscription not found"
                    )

                # Handle subscription status
                if status_value == 1:  # Active
                    subscription.status = SubscriptionStatus.ACTIVE
                    subscription.end_date = make_aware(datetime.fromtimestamp(transaction_data['expires_date'] / 1000))
                    subscription.start_date = make_aware(datetime.fromtimestamp(transaction_data['purchase_date'] / 1000))
                    subscription.price = (transaction_data['price'] / 1000)
                elif status_value == 2:  # Expired
                    subscription.status = SubscriptionStatus.EXPIRED
                elif status_value == 3:  # Billing retry
                    subscription.status = SubscriptionStatus.PENDING
                elif status_value == 4:  # Billing grace period
                    subscription.status = SubscriptionStatus.PENDING
                elif status_value == 5:  # Revoked due to price increase consent issue
                    subscription.status = SubscriptionStatus.CANCELLED
                elif status_value == 6:  # Pending free trial or intro offer
                    subscription.status = SubscriptionStatus.PENDING
                elif status_value == 7:  # Paused
                    subscription.status = SubscriptionStatus.PENDING
                elif status_value == 8:  # Revoked due to refund or user action
                    subscription.status = SubscriptionStatus.CANCELLED
                elif status_value == 9:  # Pending renewal due to price increase consent
                    subscription.status = SubscriptionStatus.PENDING
                else:
                    return json_response(
                        message="Unknown subscription status",
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        error="Invalid subscription status"
                    )

                # Save the updated subscription
                subscription.save()

                return json_response(
                    message="Subscription updated successfully",
                    status_code=status.HTTP_200_OK,
                    success=True
                )

            except Exception as e:
                return json_response(
                    message="Error processing subscription",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    success=False,
                    error=str(e),
                )

        except jwt.DecodeError as e:
            return json_response(
                message="Error decoding JWT",
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                error=str(e),
            )
        except Exception as e:
            return json_response(
                message="Error processing webhook",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                error=str(e),
            )


            

class GetSubscriptionDetailsAPIView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]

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
                    error="No subscriptions found"
                )

            # Construct the result data
            subscription_data = SubscriptionsSerializer(subscription).data if subscription else "not subscribed"


            return json_response(
                result=subscription_data,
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
