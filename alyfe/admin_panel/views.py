from users.models import *
from socials.models import *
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
            total_shared_messages = Messages.objects.all().count()
            user_data = {
                "total_user": user_count,
                "active_user": active_user_count,
                "inactive_user": inactive_user_count,
                "total_revenue": 0,
                "active_subscriptions": 0,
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
    authentication_classes = [TokenAuthentication]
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

            user_data = User.objects.filter(role="user", deleted_at = None).order_by("-created_at")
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
                    "total_shared_messages": Messages.objects.filter(sender_id=user.id).count(),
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
                        user_id=user_id
                    ).count()
                except Exception as e:
                    total_shared_messages = 0
                # try:
                #     subscription = Subscription.objects.get(user_id=user_id)
                # except Exception as e:
                #     subscription = None

                user_data = {
                    "id": user.id,
                    "name": user.fullname,
                    "email": user.email,
                    "phone_no": user.phone_no,
                    "role": user.role,
                    "status": user.status,
                    "total_shared_messages": total_shared_messages,
                    "subscription_plan": "No Subscription Plan",
                    "expiry_date": "No Subscription Plan",
                    "purchase_on": "No Subscription Plan",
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
                message="Something went wrong",
                error=str(e),
            )




    def delete(self, request):
        try:
            # Authenticate user
            user_id = request.query_params.get("user_id")
            

            # Manually check if user exists
            try:
                user_to_delete = User.objects.get(id=user_id)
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


            # Delete associated device records
            UserDevice.objects.filter(user_id=user_to_delete.id).delete()

            # Delete associated session records
            # Sessions.objects.filter(user_id=user_to_delete.id).delete()

            user_to_delete.deleted_at = now()
            user_to_delete.status = STATUS_CHOICES.INACTIVE
            User.objects.filter(id=user_to_delete.id).delete()
            user_to_delete.save()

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


# class UserUpdateView(APIView):
#     authentication_classes = [TokenAuthentication]
#     permission_classes = [IsAdmin]

#     def put(self, request):
#         try:
#             user_id = request.query_params.get("id")
#             user = get_object_or_404(User, id=user_id)

#             serializer = UsersSerializer(user, data=request.data, partial=True)
#             if serializer.is_valid():
#                 serializer.save()
#                 return json_response(
#                     status_code=status.HTTP_200_OK,
#                     success=True,
#                     result=serializer.data,
#                     message="User updated successfully",
#                 )
#             else:
#                 return json_response(
#                     status_code=status.HTTP_400_BAD_REQUEST,
#                     success=False,
#                     result=serializer.errors,
#                     message="Invalid data",
#                 )
#         except Exception as e:
#             return json_response(
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 success=False,
#                 result={},
#                 message="Something went wrong",
#                 error=str(e),
#             )


class ResetPasswordByOldPasswordView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def post(self, request):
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
        
        
        
        
        
class UserDeleteView(APIView):
    
    def delete(self, request):
        try:
            email = request.query_params.get("email")
            user = get_object_or_404(User, email=email)
            user.delete()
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
                message="Something went wrong",
                error=str(e),
            )