from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import BasePermission
# from utilities.constantsMessages import RoleStatusChoices
# from restaurant_dashboard.models import Restaurant
from dotenv import load_dotenv
import os

load_dotenv()

class APIKeyAuthentication(BaseAuthentication):
    # Custom authentication class to authenticate requests based on API key in headers.
    # authentication_classes = [JWTAuthentication]

    def authenticate(self, request):
        # print("X-API-Key Authentication class called")
        api_key = request.headers.get('X-API-KEY')

        # Check whether api key is valid or not
        print("Middleware checked")

        if api_key != os.getenv('X-API-KEY'):
            raise PermissionDenied('Invalid or missing API key.')

        # If the API key is valid, return None
        return None


class TokenAuthentication(BaseAuthentication):
    authentication_classes = [JWTAuthentication]

    def authenticate(self, request):
        print("Token Authentication class called")
        token = request.META.get('HTTP_AUTHORIZATION')
        if not token:
            raise AuthenticationFailed('Token not found')
        try:
            jwt_object = JWTAuthentication()
            validated_token = jwt_object.get_validated_token(
                token.split(" ")[1])
            current_user = jwt_object.get_user(validated_token)
        except AuthenticationFailed as e:
            raise AuthenticationFailed('Invalid Token')

        if not current_user:
            raise AuthenticationFailed('Invalid user')

        request.cur_user = current_user
        return None


# class IsAdmin(BasePermission):

#     def has_permission(self, request, view):
#         # Check if the user has super admin role or not
#         if request.cur_user.role != RoleStatusChoices.SUPER_ADMIN:
#             raise PermissionDenied("Not Authorized to hit this request")
#         # print("Admin class", request.cur_user.role)
#         return True


# class IsRestaurantAdmin(BasePermission):

#     def has_permission(self, request, view):
#         # Check if the user has super admin role or not
#         if request.cur_user.role != RoleStatusChoices.ADMIN_ROLE:
#             raise PermissionDenied("Not Authorized to hit this request")
#         # print("Restaurant Admin class", request.cur_user.role)
#         admin_data = request.cur_user
#         request.restaurant = Restaurant.objects.get(
#             admin_id=admin_data.id)
#         return True
