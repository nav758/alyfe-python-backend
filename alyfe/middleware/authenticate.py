from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.exceptions import PermissionDenied
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework.permissions import BasePermission
from users.models import ROLE_CHOICES
from django.conf import settings
from jwt.exceptions import ExpiredSignatureError
import jwt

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




class InvalidTokenException(APIException):
    status_code = 400
    default_detail = "Token is invalid"
    default_code = "invalid_token"


class TokenExpiredException(APIException):
    status_code = 401
    default_detail = 'Token has expired.'
    default_code = 'token_expired'



class TokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header:
            raise AuthenticationFailed('Token not found.')

        try:
            prefix, token = auth_header.split(' ')
            if prefix.lower() != 'bearer':
                raise AuthenticationFailed('Invalid token header.')

            # Optional: decode manually to detect expiration early
            jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])

            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)

        except ExpiredSignatureError:
            raise TokenExpiredException()

        except (TokenError, InvalidToken, jwt.exceptions.DecodeError):
            raise InvalidTokenException()

        if not user:
            raise AuthenticationFailed("Invalid user.")

        request.cur_user = user
        return (user, validated_token)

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


class IsUserAlive(BasePermission):

    def has_permission(self, request, view):
        # Check if the user verify their account or not
        # print("Permission class : ",request.cur_user.is_verified)
        user = request.cur_user
        print(user.is_alive)
        if not user.is_alive:
            raise PermissionDenied("User is marked as death. Don't have permission to do action")
        
        return True
    