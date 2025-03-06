from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import BasePermission
from users.models import ROLE_CHOICES
# from restaurant_dashboard.models import Restaurant
from dotenv import load_dotenv
import os

load_dotenv()

class APIKeyAuthentication(BaseAuthentication):

    def authenticate(self, request):
        api_key = request.headers.get('X-API-KEY')
        
        print("Middleware checked", api_key, os.getenv('X-API-KEY'))
        
        if request.path.startswith('/swagger/'):
            return None

        if api_key != os.getenv('X-API-KEY'):
            raise PermissionDenied('Invalid or missing API key.')

        return None


class TokenAuthentication(BaseAuthentication):
    authentication_classes = [JWTAuthentication]

    def authenticate(self, request):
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


class IsAdmin(BasePermission):

    def has_permission(self, request, view):
        if request.cur_user.role != ROLE_CHOICES.ADMIN:
            raise PermissionDenied("Not Authorized to hit this request")
        return True


class IsVerifiedUser(BasePermission):

    def has_permission(self, request, view):
        # Check if the user verify their account or not
        # print("Permission class : ",request.cur_user.is_verified)
        verified = True
        # if not request.cur_user.is_verified:
        if not verified:
            raise PermissionDenied("Not verified for accessing request. Please verify your account")
        
        # Doubt Do i have to add current user in req obj or not?
        return True
