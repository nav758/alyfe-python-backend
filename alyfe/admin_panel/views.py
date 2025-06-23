from users.models import *
from socials.models import *
from socials.serializers import *
from subscription_app.models import *
from utils.utilities import *
from utils.constantsMessages import *
from rest_framework import status
from rest_framework.views import APIView
from django.db.models import Count
from rest_framework.response import Response
from django.db.models.functions import ExtractMonth
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication, IsAdmin
from django.shortcuts import get_object_or_404
from users.serializers import UsersSerializer
from django.db.models import Q
from datetime import datetime
from django.core.paginator import Paginator
import math
from django.utils.timezone import now, timedelta
from django.db.models import Sum

class AdminDashboardView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):

        try:
            user_count = User.objects.filter(role="user").all().count()
            active_user_count = User.objects.filter(
                status="active", role="user"
            ).count()
            inactive_user_count = User.objects.filter(
                status="inactive", role="user"
            ).count()
            subscription = Subscriptions.objects.filter(status="active").count()
            total_revenue = (
                Subscriptions.objects.aggregate(
                    total_price=Sum("price")
                )["total_price"]
                or 0
            )

            total_shared_messages = Messages.objects.all().count()
            user_data = {
                "total_user": user_count,
                "active_user": active_user_count,
                "inactive_user": inactive_user_count,
                "total_revenue": total_revenue,
                "active_subscriptions": subscription,
                "tatal_shared_messages": total_shared_messages,
            }
            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result=user_data,
                message="User Data fetched successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


class TotalUsersMonthWise(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            # Initialize a dictionary with all months and count set to 0
            months = {
                1: {"month_name": "Jan", "count": 0},
                2: {"month_name": "Feb", "count": 0},
                3: {"month_name": "Mar", "count": 0},
                4: {"month_name": "Apr", "count": 0},
                5: {"month_name": "May", "count": 0},
                6: {"month_name": "Jun", "count": 0},
                7: {"month_name": "Jul", "count": 0},
                8: {"month_name": "Aug", "count": 0},
                9: {"month_name": "Sep", "count": 0},
                10: {"month_name": "Oct", "count": 0},
                11: {"month_name": "Nov", "count": 0},
                12: {"month_name": "Dec", "count": 0},
            }

            # Fetch user data from the database
            user_data = (
                User.objects.filter(
                    role="user"  # Replace "user" with the actual role value
                )
                .annotate(month=ExtractMonth("created_at"))
                .values("month")
                .annotate(total=Count("id"))
            )

            # Update the months dictionary with the actual data
            for data in user_data:
                month_number = data["month"]
                if month_number in months:
                    months[month_number]["count"] = data["total"]

            # Convert the dictionary to a list of values
            result = list(months.values())

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result=result,
                message="User Data fetched successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


class UsersDetailslogView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            search_query = request.query_params.get("search", "")
            start_date = request.query_params.get("start_date", None)
            end_date = request.query_params.get("end_date", None)

            user_data = User.objects.filter(role="user", deleted_at=None).order_by(
                "-created_at"
            )
            if search_query:
                user_data = user_data.filter(
                    Q(fullname__icontains=search_query)
                    | Q(email__icontains=search_query)
                    | Q(phone_no__icontains=search_query)
                )
            # Apply date range filter
            if start_date and end_date:
                try:
                    start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
                    end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
                    user_data = user_data.filter(
                        created_at__date__range=[start_date, end_date]
                    )
                except ValueError:
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message="Invalid date format. Use YYYY-MM-DD.",
                    )

            users_list = user_data.all()

            users_list = user_data.all()
            """ PAGINATION """
            page_number = int(request.GET.get("page")) if request.GET.get("page") else 1
            total_count = int(len(users_list))
            limit = int(request.GET.get("limit")) if request.GET.get("limit") else 10

            users_list_data = []
            if not (page_number <= 0 or page_number > math.ceil(total_count / limit)):
                paginator = Paginator(users_list, limit)
                page_obj = paginator.get_page(page_number)
                users_list_data = list(page_obj.object_list)

            response_data = [
                {
                    "id": user.id,
                    "name": user.fullname,
                    "email": user.email,
                    "phone_no": user.phone_no,
                    "role": user.role,
                    "total_shared_messages": Messages.objects.filter(
                        sender_id=user.id
                    ).count(),
                    "status": user.status,
                    "created_at": user.created_at,
                    "updated_at": user.updated_at,
                }
                for user in users_list_data
            ]
            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={"rows": response_data, "count": total_count},
                message="Users list fetched successfully",
                error="",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


class UserDetailViewBYUserId(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            if not user_id:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="user_id is required",
                )

            try:
                user = User.objects.get(id=user_id)

                try:
                    total_shared_messages = Messages.objects.filter(
                        sender_id=user_id
                    ).count()
                except Exception as e:
                    total_shared_messages = 0

                try:
                    subscription = Subscriptions.objects.get(user_id=user_id)
                    subscription_plan = SubscriptionPlans.objects.get(
                        id=subscription.plan_id
                    )
                except Exception as e:
                    subscription = None

                user_data = {
                    "id": user.id,
                    "name": user.fullname,
                    "email": user.email,
                    "phone_no": user.phone_no,
                    "role": user.role,
                    "status": user.status,
                    "total_shared_messages": total_shared_messages,
                    "subscription_plan": (
                        subscription_plan.plan_type
                        if subscription
                        else "No Subscription"
                    ),
                    "expiry_date": (
                        subscription.end_date if subscription else None
                    ),
                    "purchase_on": (
                        subscription.start_date if subscription else None
                    ),
                    "created_at": user.created_at,
                    "updated_at": user.updated_at,
                }
            except User.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="User not found",
                )

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result=user_data,
                message="User Data fetched successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )

    def patch(self, request):
        try:
            user_id = request.query_params.get("user_id")
            status_value = request.query_params.get("status")
            user = get_object_or_404(User, id=user_id)

            user.status = status_value
            user.save()

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={"id": user.id, "status": user.status},
                message="User status updated successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def delete(self, request):
        try:
            # Authenticate user
            user_id = request.query_params.get("user_id")

            # Manually check if user exists
            try:
                user_to_delete = User.objects.get(id=user_id)
                notification = Notifications.objects.filter(user_email = user_to_delete.email)
                notification.delete()
            except User.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                    error=UserErrorConst.USER_NOT_FOUND,
                )

            # Check if user is already deleted
            if user_to_delete.deleted_at is not None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_ALREADY_DELETED,
                    error=UserErrorConst.USER_ALREADY_DELETED,
                )
            try:    
                FamilyMember.objects.filter(receiver_mail=user_to_delete.email).delete()
                FamilyMember.objects.filter(sender_id=user_to_delete.id).delete()
            except Exception as e:
                pass
            # Delete associated device records
            # UserDevice.objects.filter(user_id=user_to_delete.id).delete()

            # Delete associated session records
            # Sessions.objects.filter(user_id=user_to_delete.id).delete()

            # hard delete user
            user_to_delete.delete()

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={},
                message="User deleted successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class ResetPasswordByOldPasswordView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def patch(self, request):
        try:
            user_id = request.cur_user.id
            old_password = request.data.get("old_password")
            new_password = request.data.get("new_password")
            confirm_password = request.data.get("confirm_password")

            if not CheckValidations.validate_password(new_password):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.INVALID_PASSWORD,
                    error=ErrorConst.INVALID_PASSWORD,
                )

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="User not found",
                )

            if not user.check_password(old_password):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Old password is incorrect",
                )

            if new_password != confirm_password:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="New password and confirm password does not match",
                )

            if old_password == new_password:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                    error=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                )
            user.set_password(new_password)
            user.save()

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={},
                message="Password updated successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


class MessagelogView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            # Extract query parameters
            start_date = request.query_params.get("start_date")
            end_date = request.query_params.get("end_date")
            search_query = request.query_params.get("search", "")
            page_number = int(request.query_params.get("page", 1))
            limit = int(request.query_params.get("limit", 10))

            # Base query: Filter out deleted messages and order by creation time
            messages_data = Messages.objects.filter(deleted_at=None).order_by(
                "-created_at"
            )

            # Apply date range filter
            if start_date:
                start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
                messages_data = messages_data.filter(created_at__date__gte=start_date)
            if end_date:
                end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
                messages_data = messages_data.filter(created_at__date__lte=end_date)
            if search_query:
                messages_data = messages_data.filter(
                    Q(title__icontains=search_query)
                    | Q(desc__icontains=search_query)
                    | Q(event_type__icontains=search_query)
                    | Q(
                        sender_id__fullname__icontains=search_query
                    )  # Filter by sender's fullname
                )

            # Paginate the queryset
            paginator = Paginator(messages_data, limit)
            page_obj = paginator.get_page(page_number)

            # Manually construct the response data
            rows = []
            for message in page_obj:

                rows.append(
                    {
                        "id": str(message.id),
                        "upload_date": message.created_at.strftime("%d-%m-%Y"),
                        "title": message.title,
                        "desc": message.desc,
                        "event_type": message.event_type,
                        "media_url": message.media_url,
                        "scheduled_date_time": message.scheduled_date_time.isoformat(),
                        "sender_name": message.sender_id.fullname,
                        "sender_email": message.sender_id.email,
                        "sender_id": message.sender_id.id,
                    }
                )

            # Custom response structure
            response_data = {
                "status_code": status.HTTP_200_OK,
                "success": True,
                "result": {
                    "rows": rows,
                    "count": paginator.count,
                },
                "message": "Messages list fetched successfully",
                "error": "",
            }

            return Response(response_data)

        except Exception as e:
            # Error response structure
            error_response = {
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "success": False,
                "result": {},
                "message": "Something went wrong",
                "error": str(e),
            }
            return Response(error_response)


class MessagesharedView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            message_id = request.query_params.get("message_id")
            if not message_id:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="message_id is required",
                )
            try:
                message = Messages.objects.get(id=message_id)
                sender_id = str(message.sender_id.id)

            except Messages.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="Message not found",
                )

            shared = MessageReceivers.objects.filter(message_id=message_id)

            if not shared:
                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=False,
                    result={
                        "receiver_name": "No receiver found",
                        "receiver_relation": "No relation found",
                    },
                    message="Receiver not found",
                )

            print(shared)
            response_data = []
            for s in shared:
                receiver_id_mail = s.receiver_id.email
                print(receiver_id_mail, "shivam54367@gmail.com")
                
                sender = User.objects.get(id=sender_id)
                receiver_user = User.objects.get(email=receiver_id_mail)
                
                relation = FamilyMember.objects.filter(
                    sender_id=sender_id,
                    receiver_mail=receiver_id_mail,
                ).first()
                if relation:
                    relation = relation.sender_relation
                else:
                    relation = FamilyMember.objects.filter(
                        sender_id=receiver_user.id,
                        receiver_mail=sender.email,
                    ).first()
                    relation = relation.receiver_relation
                print(sender_id, receiver_id_mail)
                print(relation)

                response_data.append(
                    {
                        "receiver_name": s.receiver_id.fullname,
                        "receiver_relation": relation,
                        "receiver_email": s.receiver_id.email,
                        "receiver_phone_no": s.receiver_id.phone_no,
                        "receiver_role": s.receiver_id.role,
                        "receiver_status": s.receiver_id.status,
                        "receiver_created_at": s.receiver_id.created_at,
                        "receiver_updated_at": s.receiver_id.updated_at,
                    }
                    )

            return json_response(
                status_code=status.HTTP_200_OK,
                result=response_data,
                message="Message shared details fetched successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


class MessageDetailView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            id = request.query_params.get("message_id")
            if not id:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="message_id is required",
                )
            try:
                message = Messages.objects.get(id=id)
            except Messages.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="Message not found",
                )
            message_serializer = MessageSerializer(message)
            return json_response(
                status_code=status.HTTP_200_OK,
                result=message_serializer.data,
                message="Message details fetched successfully",
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="Something went wrong",
                error=str(e),
            )


# class UserDeleteView(APIView):

#     def delete(self, request):
#         try:
#             id = request.query_params.get("id")
#             if not id:
#                 return json_response(
#                     status_code=status.HTTP_400_BAD_REQUEST,
#                     success=False,
#                     message="User ID is required",
#                     result={},
#                 )
                
            

#             user = User.objects.get(id=id)
#             notification = Notifications.objects.filter(user_email = user.email)
#             if not notification:
#                 print("No notification found")
#             print(notification)
#             notification.delete()
#             user.delete()

#             return json_response(
#                 status_code=status.HTTP_200_OK,
#                 success=True,
#                 result={},
#                 message="User deleted successfully",
#             )

#         except User.DoesNotExist:
#             return json_response(
#                 status_code=status.HTTP_404_NOT_FOUND,
#                 success=False,
#                 message="User not found",
#                 result={},
#             )

#         except Exception as e:
#             return json_response(
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 success=False,
#                 message="Something went wrong",
#                 error=str(e) if e else "Unknown error",
#                 result={},
#             )


class PaymentsLogView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            # Extract query parameters for filtering
            search_query = request.query_params.get("search", "")
            start_date = request.query_params.get("start_date", None)
            end_date = request.query_params.get("end_date", None)
            page_number = int(request.query_params.get("page", 1))
            limit = int(request.query_params.get("limit", 10))

            # Base query: Filter active subscriptions
            subscriptions = Subscriptions.objects.filter(deleted_at=None).order_by("-created_at")

            # Apply search filter
            if search_query:
                subscriptions = subscriptions.filter(
                    Q(user__fullname__icontains=search_query) |
                    Q(transaction_id__icontains=search_query) |
                    Q(plan__plan_type__icontains=search_query)
                )

            # Apply date range filter
            if start_date:
                start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
                subscriptions = subscriptions.filter(created_at__date__gte=start_date)
            if end_date:
                end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
                subscriptions = subscriptions.filter(created_at__date__lte=end_date)

            # Paginate the queryset
            paginator = Paginator(subscriptions, limit)
            page_obj = paginator.get_page(page_number)

            # Construct the response data
            rows = []
            for subscription in page_obj:
                rows.append({
                    "username": subscription.user.fullname,
                    "transaction_id": subscription.transaction_id,
                    "subscription_type": subscription.plan.plan_type,
                    "amount": subscription.price,
                    "currency": subscription.currency,
                    "created_at": subscription.created_at,
                })

            # Custom response structure
            response_data = {
                "status_code": status.HTTP_200_OK,
                "success": True,
                "result": {
                    "rows": rows,
                    "count": paginator.count,
                },
                "message": "Payments log fetched successfully",
                "error": "",
            }

            return Response(response_data)

        except Exception as e:
            # Error response structure
            error_response = {
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "success": False,
                "result": {},
                "message": "Something went wrong",
                "error": str(e),
            }
            return Response(error_response)
