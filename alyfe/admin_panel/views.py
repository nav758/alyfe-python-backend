from users.models import *
from socials.models import *
from utils.utilities import json_response
from rest_framework import status
from rest_framework.views import APIView
from django.db.models import Count  
from rest_framework.response import Response
from django.db.models.functions import ExtractMonth
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication, IsAdmin



class AdminDashboardView(APIView):
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]
    def get(self, request):
        
        try:
            user_count = User.objects.filter(role="user").all().count()
            active_user_count = User.objects.filter(status="active", role="user").count()
            inactive_user_count = User.objects.filter(status="inactive", role="user").count()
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
    authentication_classes = [TokenAuthentication, APIKeyAuthentication]
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            user_data = User.objects.filter(
                role="user"  # Replace "user" with the actual role value
            ).annotate(
                month=ExtractMonth('created_at')
            ).values('month').annotate(
                total=Count('id')
            ).order_by('month')

            # Format the response
            result = [
                {"month": data["month"], "total": data["total"]}
                for data in user_data
            ]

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
            user_data = User.objects.filter(
                role="user"  
            ).order_by('-created_at')
            responce_data = []
            for user in user_data:
                user_data = {
                    "id": user.id,
                    "name": user.fullname,
                    "email": user.email,
                    "phone_no": user.phone_no,
                    "role": user.role,
                    "status": user.status,
                    "created_at": user.created_at,
                    "updated_at": user.updated_at,
                }
                responce_data.append(user_data)
            
            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result=responce_data,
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