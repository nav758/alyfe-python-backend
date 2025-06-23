# from datetime import timezone
from rest_framework import status
from rest_framework.views import APIView
from .models import (
    User,
    UserDevice,
    Sessions,
    OTPRequests,
    ROLE_CHOICES,
    STATUS_CHOICES,
    Guardians
)
from .serializers import (
    UserRegisterSerializer,
    UserLoginSerializer,
    UsersSerializer,
    UserDeviceSerializer,
    SessionSerializer,
    OTPSerializer,
    GuardiansSerializer
)
from utils.utilities import run_notification
from socials.serializers import *
from subscription_app.models import Subscriptions
from socials.models import *
from subscription_app.serializers import SubscriptionsSerializer
import jwt
import requests
from django.conf import settings
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication, IsUserAlive
from rest_framework.exceptions import AuthenticationFailed
from utils.utilities import json_response, CheckValidations, get_tokens
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from utils.constantsMessages import ErrorConst, UserErrorConst
from django.shortcuts import get_object_or_404
from django.contrib.auth.hashers import make_password, check_password
from django.utils.timezone import now, timedelta
from django.core.mail import send_mail
import random
from dotenv import load_dotenv
import os
from twilio.rest import Client
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from socials.models import *
import logging
from utils.template import *
from django.db.models import Q


load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)


def add_recevier_id_in_family_member(user_email, user):
    family_members = FamilyMember.objects.filter(receiver_mail=user_email)
    print("family_members", family_members)
    if family_members.exists():
        for family_member in family_members:
            family_member.receiver_id = user
            family_member.save()
    

def send_sms(to_phone_number, message):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_phone_number = +18287603770

    # Initialize Twilio Client
    client = Client(account_sid, auth_token)
    print("client", client)

    try:
        message = client.messages.create(
            body=message, from_=from_phone_number, to=to_phone_number
        )
        return message.sid  # Return message SID for confirmation
    except Exception as e:
        print(f"Error: {e}")
        return None





class UserRegisterView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        try:

            with transaction.atomic():
                data = request.data
                email = data.get("email", None)
                password = data.get("password", None)
                fullname = data.get("fullname", None)
                phone_no = data.get("phone_no", None)
                country_code = data.get("country_code", None)
                profile_pic_url = data.get("profile_pic_url", None)
                role = data.get("role", ROLE_CHOICES.USER)
                device_token = data.get("device_token", None)
                device_id = data.get("device_id", None)
                device_type = data.get("device_type", None)
                os = data.get("os", None)
                

                required_fields = {
                    "Email": email,
                    "Password": password,
                    "Fullname": fullname,
                    "Phone number": phone_no,
                    "Country code": country_code,
                    "Profile pic": profile_pic_url,
                    "role": role,
                    "Device id": device_id,
                    "Device type": device_type,
                    "OS": os,
                }
                if email: 
                    email = str(email).strip().lower()
                if validation_response := CheckValidations.check_missing_fields(
                    required_fields=required_fields
                ):
                    return validation_response
                print("Email : ", email)
                if not CheckValidations.validate_email(email):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=ErrorConst.INVALID_EMAIL,
                        error=ErrorConst.INVALID_EMAIL,
                    )

                pass_res = CheckValidations.validate_password(password)
                if pass_res != True:  # If the password is invalid, return the error message
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=pass_res,
                        error=pass_res,
                    )

                if not CheckValidations.validate_role(role):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=ErrorConst.INVALID_ROLE,
                        error=ErrorConst.INVALID_ROLE,
                    )
                if User.objects.filter(phone_no=phone_no).exists():
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message="User already exist with this phone number",
                        error="User already exist with this phone number",
                    )

                if User.objects.filter(email=email).exists():
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=UserErrorConst.USER_ALREADY_EXIST,
                        error=UserErrorConst.USER_ALREADY_EXIST,
                    )

                if not CheckValidations.validate_phone(phone_no):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message="Invalid phone number",
                        error="Invalid phone number",
                    )

                user_data = {
                    "fullname": fullname,
                    "email": email,
                    "password": password,
                    "profile_pic_url": profile_pic_url,
                    "phone_no": phone_no,
                    "country_code": country_code,
                    "role": role,
                }
                print("User Data : ", user_data)

                

                register_serializer = UserRegisterSerializer(data=user_data)
                if register_serializer.is_valid():
                    user = register_serializer.save()
                    tokens = get_tokens(user)

                    try:
                        UserDevice.objects.filter(device_id=device_id).delete()
                    except Exception as e:
                        return json_response(
                            success=False,
                            message="Device not deleted properly",
                            error=str(e),
                            result={},
                            status_code=status.HTTP_400_BAD_REQUEST,
                        )

                    serialize_device_data = {
                        "user_id": user.id,
                        "device_token": device_token,
                        "device_id": device_id,
                        "device_type": device_type,
                        "os": os,
                    }
                    user_device_serializer = UserDeviceSerializer(
                        data=serialize_device_data
                    )
                    if user_device_serializer.is_valid():
                        user_device_serializer.save()
                    else:
                        return json_response(
                            success=False,
                            message="Device not valid",
                            error=user_device_serializer.errors,
                            result={},
                            status_code=status.HTTP_401_UNAUTHORIZED,
                        )

                    try:
                        Sessions.objects.filter(
                            user_device_id=user_device_serializer.data["id"]
                        ).delete()
                    except Exception as e:
                        return json_response(
                            success=False,
                            message="Sessions not deleted properly",
                            error=str(e),
                            result={},
                            status_code=status.HTTP_400_BAD_REQUEST,
                        )

                    serialize_session_data = {
                        "user_id": user.id,
                        "access_token": tokens.get("access_token"),
                        "refresh_token": tokens.get("refresh_token"),
                        "user_device_id": user_device_serializer.data.get("id"),
                    }
                    session_serializer = SessionSerializer(data=serialize_session_data)
                    if session_serializer.is_valid():
                        session_serializer.save()
                    else:
                        return json_response(
                            success=False,
                            message="Session not valid",
                            error=session_serializer.errors,
                            result={},
                            status_code=status.HTTP_401_UNAUTHORIZED,
                        )
                    # Fetch subscription and message creation status
                    subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
                    subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
                    messages_count = Messages.objects.filter(sender_id=user.id).count()
                    subscription_required_for_message_creation = False

                    if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                        subscription_required_for_message_creation = True

                    add_recevier_id_in_family_member(user.email, user)
                    response_data = {
                        "id": user.id,
                        "fullname": user.fullname,
                        "phone_no": user.phone_no,
                        "country_code": user.country_code,
                        "profile_pic_url": user.profile_pic_url,
                        "email": user.email,
                        "is_email_verified": user.is_email_verified,
                        "is_phone_verified": user.is_phone_verified,
                        "status": user.status,
                        "user_type": user.role,
                        "subscription": subscription_data,
                        "subscription_required_for_message_creation": subscription_required_for_message_creation,
                        "createdAt": user.created_at,
                        "updatedAt": user.updated_at,
                        "deletedAt": user.deleted_at,
                        "is_alive": user.is_alive,
                        "access_token": tokens.get("access_token"),
                        "refresh_token": tokens.get("refresh_token"),
                    }

                    return json_response(
                        status_code=status.HTTP_201_CREATED,
                        result=response_data,
                        message="User registered successfully",
                        success=True,
                    )

                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result=register_serializer.errors,
                    message=register_serializer.errors,
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class UserLoginView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        try:
            with transaction.atomic():
                data = request.data
                email = data.get("email")
                password = data.get("password")
                device_token = data.get("device_token")
                device_id = data.get("device_id")
                device_type = data.get("device_type")
                os = data.get("os")

                # Validate required fields
                required_fields = {
                    "Email": email,
                    "Password": password,
                    "Device id": device_id,
                    "Device type": device_type,
                    "OS": os,
                }
                
                if validation_response := CheckValidations.check_missing_fields(required_fields):
                    return validation_response
                if email: 
                    email = str(email).strip().lower()
                
                # Validate email and password format
                if not CheckValidations.validate_email(email):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        message=ErrorConst.INVALID_EMAIL,
                        error=ErrorConst.INVALID_EMAIL,
                    )
                if not CheckValidations.validate_password(password):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        message=ErrorConst.INVALID_PASSWORD,
                        error=ErrorConst.INVALID_PASSWORD,
                    )

                # Fetch user and validate status
                user = User.objects.filter(email=email).first()
                if not user or user.deleted_at or user.status != STATUS_CHOICES.ACTIVE:
                    return json_response(
                        status_code=status.HTTP_403_FORBIDDEN,
                        success=False,
                        message="User not found",
                        error=UserErrorConst.INVALID_USER_CONST,
                    )

                # Authenticate user
                if not authenticate(email=email, password=password):
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        message=ErrorConst.INVALID_CREDENTIALS,
                        error=ErrorConst.INVALID_CREDENTIALS,
                    )

                # Generate tokens
                tokens = get_tokens(user)

                try:
                    # Validate device data using serializer
                    device_data = {
                        'user_id': user.id,
                        'device_token': device_token,
                        'device_id': device_id,
                        'device_type': device_type,
                        'os': os,
                    }

                    # Check if the device already exists for the user
                    existing_device = UserDevice.objects.filter(user_id=user.id, device_id=device_id).first()

                    if existing_device:
                        # Update the existing device record
                        existing_device.device_token = device_token
                        existing_device.device_type = device_type
                        existing_device.os = os
                        existing_device.save()
                        user_device_serializer = None
                    else:
                        # Create a new device entry if not found
                        user_device_serializer = UserDeviceSerializer(data=device_data)
                        
                        if not user_device_serializer.is_valid():
                            return json_response(
                                success=False,
                                message="Invalid device data",
                                error=user_device_serializer.errors,
                                result={},
                                status_code=status.HTTP_400_BAD_REQUEST
                            )
                        
                        user_device_serializer.save()

                        # Check if a session already exists for the user and device_id
                        existing_session = Sessions.objects.filter(user_id=user.id, user_device_id=user_device_serializer.data.get("id")).first()
                        if existing_session:
                            # Update the existing session with new tokens
                            existing_session.access_token = tokens.get('access_token')
                            existing_session.refresh_token = tokens.get('refresh_token')
                            # existing_session.last_login = timezone.now()
                            existing_session.save()
                        else:
                            # Create a new session if not found
                            serialize_session_data = {
                                'user_id': user.id,
                                'access_token': tokens.get('access_token'),
                                'refresh_token': tokens.get('refresh_token'),
                                'user_device_id': user_device_serializer.data.get("id") if user_device_serializer else existing_device.id,
                            }
                            session_serializer = SessionSerializer(data=serialize_session_data)
                            if session_serializer.is_valid():
                                session_serializer.save()
                            else:
                                return json_response(
                                    success=False,
                                    message="Session not valid",
                                    error=session_serializer.errors,
                                    result={},
                                    status_code=status.HTTP_401_UNAUTHORIZED
                                )

                except Exception as e:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        message=ErrorConst.SOMETHING_WENT_WRONG,
                        error=str(e),
                    )

                # Fetch subscription and message creation status
                subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
                subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
                messages_count = Messages.objects.filter(sender_id=user.id).count()
                subscription_required_for_message_creation = False
                if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                    subscription_required_for_message_creation = True

                # Prepare response
                response_data = {
                    "id": user.id,
                    "fullname": user.fullname,
                    "phone_no": user.phone_no,
                    "country_code": user.country_code,
                    "profile_pic_url": user.profile_pic_url,
                    "email": user.email,
                    "is_email_verified": user.is_email_verified,
                    "is_phone_verified": user.is_phone_verified,
                    "status": user.status,
                    "user_type": user.role,
                    "is_alive": user.is_alive,
                    "subscription_data": subscription_data,
                    "subscription_required_for_message_creation": subscription_required_for_message_creation,
                    "createdAt": user.created_at,
                    "updatedAt": user.updated_at,
                    "deletedAt": user.deleted_at,
                    "access_token": tokens.get("access_token"),
                    "refresh_token": tokens.get("refresh_token"),
                }
                return json_response(
                    status_code=status.HTTP_200_OK,
                    result=response_data,
                    success=True,
                    message="Login successful",
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class SocialLoginView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        try:
            # Log the incoming request data
            logger.info(f"Request Data: {request.data}")
            print("Request Data : ", request.data)
            data = request.data
            email = data.get("email")
            fullname = data.get("fullname")
            phone_no = data.get("phone_no")
            country_code = data.get("country_code")
            profile_pic_url = data.get("profile_pic_url")
            role = data.get("role", "user")
            device_token = data.get("device_token")
            device_id = data.get("device_id")
            device_type = data.get("device_type")
            os = data.get("os")
            social_signup_type = data.get("social_signup_type")
            social_signup_id = data.get("social_signup_id")

            required_fields = {
                "Social signup type": social_signup_type,
                "Social signup id": social_signup_id,
                "Device id": device_id,
                "Device type": device_type,
                "OS": os,
            }

            if validation_response := CheckValidations.check_missing_fields(
                required_fields
            ):
                logger.warning(f"Validation Failed: {validation_response.data}")
                return validation_response

            if email:
                email = str(email).strip().lower()
                

            with transaction.atomic():
                user_data = User.objects.filter(
                    social_signup_type=social_signup_type,
                    social_signup_id=social_signup_id,
                ).first()

                # Handle case where user_data is None
                if user_data and user_data.status == "inactive":
                    return json_response(
                        success=False,
                        message="User is inactive",
                        error="User is inactive",
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )
                    
                    
                    
                if phone_no:
                    if User.objects.filter(phone_no=phone_no).exists():
                        return json_response(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            success=False,
                            result={}, 
                            message="User already exists with this phone number",
                            error="User already exists with this phone number",
                        )
                

                if not user_data and email:
                    user_data = User.objects.filter(email=email).first()
                    if user_data:
                        # Update existing user with social details
                        user_data.social_signup_type = social_signup_type
                        user_data.social_signup_id = social_signup_id
                        user_data.is_email_verified = True 
                        user_data.save()

                if not user_data:
                    # Create a new user if no existing user is found
                    user_data = User.objects.create(
                        email=email,
                        fullname=fullname,
                        profile_pic_url=profile_pic_url,
                        phone_no=phone_no,
                        country_code=country_code,
                        social_signup_type=social_signup_type,
                        social_signup_id=social_signup_id,
                        last_login=timezone.now(),
                    
                    )

                tokens = get_tokens(user_data)
                if not tokens:
                    logger.error("Token generation failed")
                    return json_response(
                        success=False,
                        message="Failed to generate tokens",
                        error="Token generation failed",
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    )
                user_data.is_email_verified= True
                user_data.last_login = timezone.now()
                user_data.save()

                try:
                    device_data = {
                        "user_id": user_data.id,
                        "device_token": device_token,
                        "device_id": device_id,
                        "device_type": device_type,
                        "os": os,
                    }

                    existing_device = UserDevice.objects.filter(
                        user_id=user_data.id, device_id=device_id
                    ).first()

                    if existing_device:
                        existing_device.device_token = device_token
                        existing_device.device_type = device_type
                        existing_device.os = os
                        existing_device.save()
                        user_device_serializer = None
                    else:
                        user_device_serializer = UserDeviceSerializer(data=device_data)

                        if not user_device_serializer.is_valid():
                            logger.warning(
                                f"Invalid Device Data: {user_device_serializer.errors}"
                            )
                            return json_response(
                                success=False,
                                message="Invalid device data",
                                error=user_device_serializer.errors,
                                result={},
                                status_code=status.HTTP_400_BAD_REQUEST,
                            )

                        user_device_serializer.save()

                        existing_session = Sessions.objects.filter(
                            user_id=user_data.id,
                            user_device_id=user_device_serializer.data.get("id"),
                        ).first()
                        if existing_session:
                            # Update the existing session with new tokens
                            existing_session.access_token = tokens.get("access_token")
                            existing_session.refresh_token = tokens.get("refresh_token")
                            existing_session.save()
                        else:
                            # Create a new session if not found
                            serialize_session_data = {
                                "user_id": user_data.id,
                                "access_token": tokens.get("access_token"),
                                "refresh_token": tokens.get("refresh_token"),
                                "user_device_id": (
                                    user_device_serializer.data.get("id")
                                    if user_device_serializer
                                    else existing_device.id
                                ),
                            }
                            session_serializer = SessionSerializer(
                                data=serialize_session_data
                            )
                            if session_serializer.is_valid():
                                session_serializer.save()
                            else:
                                logger.warning(
                                    f"Invalid Session Data: {session_serializer.errors}"
                                )
                                return json_response(
                                    success=False,
                                    message="Session not valid",
                                    error=session_serializer.errors,
                                    result={},
                                    status_code=status.HTTP_401_UNAUTHORIZED,
                                )

                except Exception as e:
                    logger.error(f"Error processing device data: {str(e)}")
                    return json_response(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        success=False,
                        message="Something went wrong",
                        error=str(e),
                    )

                # Fetch subscription and message creation status
                subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user_data.id).first()
                subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
                messages_count = Messages.objects.filter(sender_id=user_data.id).count()
                subscription_required_for_message_creation = False

                if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                    subscription_required_for_message_creation = True

                response_data = {
                    "id": user_data.id,
                    "fullname": user_data.fullname,
                    "phone_no": user_data.phone_no,
                    "country_code": user_data.country_code,
                    "profile_pic_url": user_data.profile_pic_url,
                    "email": user_data.email,
                    "is_email_verified": user_data.is_email_verified,
                    "is_phone_verified": user_data.is_phone_verified,
                    "status": user_data.status,
                    "user_type": user_data.role,
                    "is_alive": user_data.is_alive,
                    "subscription": subscription_data,
                    "subscription_required_for_message_creation": subscription_required_for_message_creation,
                    "createdAt": user_data.created_at,
                    "updatedAt": user_data.updated_at,
                    "deletedAt": user_data.deleted_at,
                    "access_token": tokens.get("access_token"),
                    "refresh_token": tokens.get("refresh_token"),
                }
                logger.info(f"Response Data: {response_data}")

                response_result = json_response(
                    status_code=status.HTTP_200_OK,
                    result=response_data,
                    success=True,
                    message="Login successful",
                )
                print("Response : ", response_result.data)
                return response_result
        except Exception as e:
            logger.error(f"Unexpected Error: {str(e)}")
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message="Something went wrong",
                error=str(e),
            )


class MobileLoginView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        try:
            data = request.data
            phone_no = data.get("phone_no")
            country_code = data.get("country_code")

            if not phone_no or not country_code:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Phone number and country code are required",
                    error="Phone number and country code are required",
                )

            if not CheckValidations.validate_phone(phone_no):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid phone number",
                    error="Invalid phone number",
                )

            user = User.objects.filter(phone_no=phone_no).first()

            if not user:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="User not found",
                    error="User not found",
                )
            if user.status != "active":
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="User is not active",
                    error="User is not active",
                )

            otp = str(random.randint(100000, 999999))
            # otp = "123456"
            print("OTP : ", otp)
            # Set expiry time to 2 minutes from now
            expires_at = timezone.now() + timezone.timedelta(minutes=5)

            # Delete any existing OTPRequests for this user and type before creating a new one
            OTPRequests.objects.filter(user_id=user).delete()

            # Save the OTP in the database
            OTPRequests.objects.create(
                user_id=user,
                otp=otp,
                otp_type="phone_verification",
                delivery_method="sms",
                is_used=False,
                expires_at=expires_at,
                updated_at=timezone.now(),
            )

            phone_no = f"{country_code}{phone_no}"
            send_sms(phone_no, f"Your OTP code is {otp}. It will expire in 5 minutes.")

            # Generate a JWT token
            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            access_token["phone_no"] = user.phone_no

            return json_response(
                status_code=status.HTTP_200_OK,
                result={
                    "phone_no": user.phone_no,
                    "country_code": user.country_code,
                    "token": str(access_token),
                },
                success=True,
                message="OTP sent successfully",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message="Something went wrong",
                error=str(e),
            )


class OTPVerificationForMobileLoginView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        data = request.data
        otp = data.get("otp")
        device_id = data.get("device_id")
        device_type = data.get("device_type")
        device_token = data.get("device_token")
        os = data.get("os")
        bypass_otp = False
        # Extract the token from the Authorization header
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth_header or not auth_header.startswith("Bearer "):
            return json_response(
                status_code=status.HTTP_401_UNAUTHORIZED,
                success=False,
                result={},
                message="Invalid token",
                error="Invalid token",
            )

        token = auth_header.split(" ")[1]
        try:
            access_token = AccessToken(token)
            phone_no = access_token.get("phone_no", None)
            print("Phone No : ", phone_no)
        except Exception as e:
            return json_response(
                success=False,
                result={},
                message="Invalid token",
                error=str(e),
            )

        try:
            # Find the user by phone number
            user = User.objects.filter(phone_no=phone_no).first()
            if not user:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="User not found",
                    error="User not found",
                )

            # Bypass OTP verification if the flag is set
            if bypass_otp:
                print("Bypassing OTP verification")
                user.is_phone_verified = True
                user.save()

                UserDevice.objects.update_or_create(
                    user_id=user,
                    device_id=device_id,
                    defaults={
                        "device_type": device_type,
                        "device_token": device_token,
                        "os": os,
                    },
                )

                tokens = get_tokens(user)

                # Fetch subscription and message creation status
                subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
                subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
                messages_count = Messages.objects.filter(sender_id=user.id).count()
                subscription_required_for_message_creation = False

                if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                    subscription_required_for_message_creation = True

                response_data = {
                    "id": user.id,
                    "fullname": user.fullname,
                    "phone_no": user.phone_no,
                    "country_code": user.country_code,
                    "profile_pic_url": user.profile_pic_url,
                    "email": user.email,
                    "is_email_verified": user.is_email_verified,
                    "is_phone_verified": user.is_phone_verified,
                    "status": user.status,
                    "user_type": user.role,
                    "is_alive": user.is_alive,
                    "subscription": subscription_data,
                    "subscription_required_for_message_creation": subscription_required_for_message_creation,
                    "createdAt": user.created_at,
                    "updatedAt": user.updated_at,
                    "deletedAt": user.deleted_at,
                    "access_token": tokens.get("access_token"),
                    "refresh_token": tokens.get("refresh_token"),
                }

                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result=response_data,
                    message="OTP bypassed successfully",
                )

            # Verify the OTP
            otp_request = OTPRequests.objects.filter(
                user_id=user, otp=otp, is_used=False
            ).first()
            if not otp_request:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid OTP",
                    error="Invalid OTP",
                )

            if timezone.now() > otp_request.expires_at:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="OTP has expired",
                    error="OTP has expired",
                )
            print("OTP : ", otp_request.otp)
            print("OTP : ", otp)
            # Check if the OTP matches
            if otp_request.otp != otp:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid OTP",
                    error="Invalid OTP",
                )

            # Mark the OTP as used
            otp_request.is_used = True
            otp_request.save()

            user.is_phone_verified = True
            user.save()

            UserDevice.objects.update_or_create(
                user_id=user,
                device_id=device_id,
                defaults={
                    "device_type": device_type,
                    "device_token": device_token,
                    "os": os,
                },
            )

            tokens = get_tokens(user)

            # Fetch subscription and message creation status
            subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
            subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
            messages_count = Messages.objects.filter(sender_id=user.id).count()
            subscription_required_for_message_creation = False

            if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                subscription_required_for_message_creation = True

            response_data = {
                "id": user.id,
                "fullname": user.fullname,
                "phone_no": user.phone_no,
                "country_code": user.country_code,
                "profile_pic_url": user.profile_pic_url,
                "email": user.email,
                "is_email_verified": user.is_email_verified,
                "is_phone_verified": user.is_phone_verified,
                "status": user.status,
                "user_type": user.role,
                "is_alive": user.is_alive,
                "subscription": subscription_data,
                "subscription_required_for_message_creation": subscription_required_for_message_creation,
                "createdAt": user.created_at,
                "updatedAt": user.updated_at,
                "deletedAt": user.deleted_at,
                "access_token": tokens.get("access_token"),
                "refresh_token": tokens.get("refresh_token"),
            }

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result=response_data,
                message="OTP verified successfully",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message="Something went wrong",
                error=str(e),
            )


class GenerateOTPView(APIView):
    authentication_classes = [APIKeyAuthentication]
    def post(self, request):
        email = request.data.get("email")
        phone_no = request.data.get("phone_no")
        country_code = request.data.get("country_code")
        otp_type = request.data.get(
            "otp_type"
        )  # e.g., 'email_verification' or 'phone_verification'
        if email: 
            email = str(email).strip().lower()
        if not email and not phone_no:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="Email or phone number is required",
                error="Email or phone number is required",
            )

        # Find the user by email or phone number
        if email:
            user = User.objects.filter(email=email).first()
            delivery_method = "email"
        else:
            user = User.objects.filter(phone_no=phone_no).first()
            delivery_method = "sms"
        print("User : ", user)
        if not user:
            return json_response(
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                result={},
                message="User not found",
                error=" User not found",
            )

        # Generate a 6-digit OTP
        otp = str(random.randint(100000, 999999))
        

        # Set expiry time to 2 minutes from now
        expires_at = timezone.now() + timezone.timedelta(minutes=5)

        # Delete any existing OTPRequests for this user and type before creating a new one
        OTPRequests.objects.filter(user_id=user).delete()

        # Save the OTP in the database
        OTPRequests.objects.create(
            user_id=user,
            otp=otp,
            otp_type="phone_verification",
            delivery_method="sms",
            is_used=False,
            expires_at=expires_at,
            updated_at=timezone.now(),
        )

        # Send the OTP via email or SMS
        if delivery_method == "email":
            send_email_verification_template(
                receiver_mail=email,
                name=user.fullname,
                otp=otp,
            )
        elif delivery_method == "sms":
            phone_no = f"{country_code}{phone_no}"
            send_sms(phone_no, f"Your verification code is {otp}. It will expire in 5 minutes.")

        # Generate a JWT token
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token
        access_token["email"] = user.email
        access_token["phone_no"] = user.phone_no

        return json_response(
            success=True,
            message="OTP sent successfully",
            result={
                "email": user.email,
                "phone_no": user.phone_no,
                "country_code": user.country_code,
                "token": str(access_token),
            },
            status_code=status.HTTP_200_OK,
        )


class VerifyOTPView(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        data = request.data
        otp = data.get("otp")
        otp_type = data.get("otp_type")
        device_id = data.get("device_id")
        device_type = data.get("device_type")
        device_token = data.get("device_token")
        os = data.get("os")
        bypass_otp = False
        
        # Extract the token from the Authorization header
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth_header or not auth_header.startswith("Bearer "):
            return json_response(
                status_code=status.HTTP_401_UNAUTHORIZED,
                success=False,
                result={},
                message="Invalid token",
                error="Invalid token",
            )

        token = auth_header.split(" ")[1]
        try:
            access_token = AccessToken(token)
            email = access_token.get("email", None)
            phone_no = access_token.get("phone_no", None)
            print("Email : ", email)
        except Exception as e:
            return json_response(
                status_code=status.HTTP_401_UNAUTHORIZED,
                success=False,
                result={},
                message="Invalid token",
                error=str(e),
            )

        if not email and not phone_no:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="Email or phone number is required",
                error="Email or phone number is required",
            )

        # Bypass OTP verification if the flag is set
        if bypass_otp:
            print("Bypassing OTP verification")
            if email:
                user = User.objects.filter(email=email).first()
            else:
                user = User.objects.filter(phone_no=phone_no).first()

            if not user:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message="User not found",
                    error="User not found",
                )

            # Mark the user as verified
            if otp_type == "email_verification":
                user.is_email_verified = True
            elif otp_type == "phone_verification":
                user.is_phone_verified = True

            user.save()

            UserDevice.objects.update_or_create(
                user_id=user,
                device_id=device_id,
                defaults={
                    "device_type": device_type,
                    "device_token": device_token,
                    "os": os,
                },
            )

            refresh = RefreshToken.for_user(user)
            access_token = refresh.access_token
            access_token["email"] = user.email
            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={
                    "token": str(access_token),
                },
                message="OTP bypassed successfully",
            )

        # Proceed with normal OTP verification
        if email:
            user = User.objects.filter(email=email).first()
        else:
            user = User.objects.filter(phone_no=phone_no).first()

        if not user:
            return json_response(
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                result={},
                message="User not found",
                error="User not found",
            )

        # Find the latest OTP for the user
        otp_request = (
            OTPRequests.objects.filter(user_id=user, otp_type=otp_type, is_used=False)
            .order_by("-created_at")
            .first()
        )

        if not otp_request:
            return json_response(
                error="OTP not found",
                message="OTP not found",
                success=False,
                result={},
                status_code=status.HTTP_404_NOT_FOUND,
            )

        # Check if the OTP is expired
        if timezone.now() > otp_request.expires_at:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="OTP has expired",
                error="OTP has expired",
            )
        print("OTP : ", otp_request.otp)
        print("OTP : ", otp)
        # Check if the OTP matches
        if otp_request.otp != otp:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="Invalid OTP",
                error="Invalid OTP",
            )

        # Mark the OTP as used
        otp_request.is_used = True
        otp_request.save()

        UserDevice.objects.update_or_create(
            user_id=user,
            device_id=device_id,
            defaults={
                "device_type": device_type,
                "device_token": device_token,
                "os": os,
            },
        )
        # Update the user's verification status
        if otp_type == "email_verification":
            user.is_email_verified = True
        elif otp_type == "phone_verification":
            user.is_phone_verified = True

        user.save()
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token
        access_token["email"] = user.email
        return json_response(
            status_code=status.HTTP_200_OK,
            success=True,
            result={
                "token": str(access_token),
            },
            message="OTP verified successfully",
        )


class UserDetailView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user_id = request.cur_user.id
            user = User.objects.get(id=user_id)
            # Fetch subscription and message creation status
            subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
            subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
            messages_count = Messages.objects.filter(sender_id=user.id).count()
            subscription_required_for_message_creation = False

            if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                subscription_required_for_message_creation = True
            response_data = {
                "id": user.id,
                "fullname": user.fullname,
                "mobile_no": user.phone_no,
                "country_code": user.country_code,
                "profile_pic_url": user.profile_pic_url,
                "email": user.email,
                "is_email_verified": user.is_email_verified,
                "is_phone_verified": user.is_phone_verified,
                "status": user.status,
                "user_type": user.role,
                "is_alive": user.is_alive,
                "subscription": subscription_data,
                "subscription_required_for_message_creation": subscription_required_for_message_creation,
                "createdAt": user.created_at,
                "updatedAt": user.updated_at,
                "deletedAt": user.deleted_at,
                # "token": tokens,
            }
            return json_response(
                status_code=status.HTTP_200_OK,
                result=response_data,
                message="User details fetched successfully",
            )

        except User.DoesNotExist:
            return json_response(
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                message="User not found",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message="Something went wrong",
                error=str(e),
            )

    def put(Self, request):
        try:
            data = request.data
            fullname = data.get("fullname")
            phone_no = data.get("phone_no")
            profile_pic_url = data.get("profile_pic_url")
            country_code = data.get("country_code")

            current_user = request.cur_user
            try:
                user = User.objects.get(id=current_user.id)
            except User.DoesNotExist as e:
                return json_response(
                    status_code=status.HTTP_403_FORBIDDEN,
                    success=False,
                    result={},
                    message=UserErrorConst.INVALID_USER_CONST,
                    error=str(e),
                )

            if not CheckValidations.validate_phone(phone_no):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid phone number",
                    error="Invalid phone number",
                )
            
            if User.objects.filter(phone_no=phone_no).exclude(id=user.id).exists():
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="This phone number is already used by another account",
                    error="Phone number already in use",
                )
            if user.phone_no == phone_no:
                user_data = {
                "fullname": fullname,
                "phone_no": phone_no,
                "country_code": country_code,
                "is_phone_verified": True,
                "profile_pic_url": profile_pic_url,
            }
            else:
                user_data = {
                                "fullname": fullname,
                                "phone_no": phone_no,
                                "country_code": country_code,
                                "is_phone_verified": False,
                                "profile_pic_url": profile_pic_url,
                            }
            
            serialize_user = UsersSerializer(user, data=user_data)
            if serialize_user.is_valid():
                serialize_user.save()
                serialize_user_data = serialize_user.data
                # Fetch subscription and message creation status
                subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
                subscription_data = SubscriptionsSerializer(subscription).data if subscription else None
                messages_count = Messages.objects.filter(sender_id=user.id).count()
                subscription_required_for_message_creation = False

                if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                    subscription_required_for_message_creation = True
                response_data = {
                    "id": serialize_user_data.get("id"),
                    "fullname": serialize_user_data.get("fullname"),
                    "mobile_no": serialize_user_data.get("phone_no"),
                    "username": serialize_user_data.get("username"),
                    "country_code": serialize_user_data.get("country_code"),
                    "is_private": serialize_user_data.get("is_private"),
                    "profile_pic_url": serialize_user_data.get("profile_pic_url"),
                    "is_phone_verified": serialize_user_data.get("is_phone_verified"),
                    "is_email_verified": serialize_user_data.get("is_email_verified"),
                    "subscription": subscription_data,
                    "is_alive": serialize_user_data.get("is_alive"),
                    "subscription_required_for_message_creation": subscription_required_for_message_creation,
                    "role": serialize_user_data.get("role"),
                    "email": serialize_user_data.get("email"),
                    "status": serialize_user_data.get("status"),
                    "user_type": serialize_user_data.get("role"),
                    "created_at": serialize_user_data.get("created_at"),
                }
                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result=response_data,
                    message=UserErrorConst.USER_PROFILE_UPDATED,
                )
        except Exception as e:
            print(e)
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
            user = request.cur_user
            if not user.is_authenticated:
                return json_response(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    success=False,
                    result={},
                    message=ErrorConst.NOT_AUTHORIZED,
                    error=ErrorConst.NOT_AUTHORIZED,
                )

            # Manually check if user exists
            try:
                user_to_delete = User.objects.get(id=user.id)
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

            # Only allow users to delete their own account unless they are admins
            if user.id != user_to_delete.id:
                return json_response(
                    status_code=status.HTTP_403_FORBIDDEN,
                    success=False,
                    result={},
                    message=ErrorConst.ACCESS_DENIED,
                    error=ErrorConst.ACCESS_DENIED,
                )

            # Delete associated device records
            try:
                FamilyMember.objects.filter(receiver_mail=user_to_delete.email).delete()
                FamilyMember.objects.filter(sender_id=user_to_delete.id).delete()
                Notifications.objects.filter(user_email=user_to_delete.email).delete()
            except Exception as e:
                pass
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


class UserLogoutView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def post(self, request):
        try:

            user_id = request.cur_user.id

            device_id = request.data.get("device_id")

            if device_id is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.SOMETHING_WENT_WRONG,
                    error=ErrorConst.DEVICE_ID_REQUIRED,
                )

            # Step 1: Blacklist the refresh token
            try:
                refresh_token = (
                    OutstandingToken.objects.filter(user_id=user_id)
                    .order_by("-created_at")
                    .first()
                    .token
                )
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception as e:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Something went wrong.",
                    error=str(e),
                )

            # Step 2: Delete user session using device_id
            try:
                user_devices = UserDevice.objects.filter(device_id=device_id)
                if user_devices.exists():
                    user_devices.delete()
            except Exception as e:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Failed to delete session",
                    error=str(e),
                )

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={},
                message="User logged out successfully.",
            )

        except AuthenticationFailed as e:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="Authentication failed.",
                error=str(e),
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message="An unexpected error occurred.",
                error=str(e),
            )


class PasswordForgot(APIView):
    authentication_classes = [APIKeyAuthentication]

    def post(self, request):
        try:
            data = request.data
            email = data.get("email", None)
            
            if email:
                email = str(email).strip().lower()
            required_fields = {
                "Email": email,
            }
            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            if not CheckValidations.validate_email(email):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.INVALID_EMAIL,
                    error=ErrorConst.INVALID_EMAIL,
                )

            try:
                user_data = User.objects.get(email=email)
                print("User : ", user_data)
            except User.DoesNotExist as e:
                return json_response(
                    status_code=status.HTTP_403_FORBIDDEN,
                    success=False,
                    result={},
                    message="User is not registered",
                    error=str(e),
                )

            # Check already generated OTP code and delete existing OTPs
            existing_otp = OTPRequests.objects.filter(user_id=user_data.id)
            if existing_otp:
                existing_otp.delete()

            # Generate OTP and send it via email
            otp_code = random.randint(100000, 999999)
            otp_expiry_time = now() + timedelta(minutes=5)
            delivery_method = "email"
            otp_type = "email_verification"
            otp_data = {
                "user_id": user_data.id,
                "otp": str(otp_code),
                "expires_at": otp_expiry_time,
                "otp_type": otp_type,
                "delivery_method": delivery_method,
                "is_used": False,
            }
            otp_serializer = OTPSerializer(data=otp_data)

            if otp_serializer.is_valid():
                otp_serializer.save()

                # Use the email template to send the OTP
                send_email_template(receiver_mail=email, name=user_data.fullname, otp=otp_code)

                print("OTP : ", otp_serializer.data)
            else:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="OTP is not saved",
                    error=otp_serializer.errors,
                )

            print(otp_data)
            refresh = RefreshToken.for_user(user_data)
            access_token = refresh.access_token
            access_token["email"] = email
            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={
                    "token": str(access_token),
                },
                message=ErrorConst.RESET_CODE_SENT_TO_YOUR_MAIL,
            )
        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class PasswordReset(APIView):
    authentication_classes = [APIKeyAuthentication]
    def patch(self, request):
        try:
            data = request.data
            token = request.META.get("HTTP_AUTHORIZATION")
            new_password = data.get("new_password")
            device_id = data.get("device_id")
            required_fields = {
                "New Password": new_password,
                "Device id": device_id,
            }
            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            if token is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Token is invalid or missing",
                )

            token = token.split(" ")[1]
            access_token = token
            token = AccessToken(access_token)
            email = token["email"]

            if not CheckValidations.validate_email(email):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.INVALID_EMAIL,
                    error=ErrorConst.INVALID_EMAIL,
                )

            pass_res = CheckValidations.validate_password(new_password)
            if pass_res != True:  # If the password is invalid, return the error message
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=pass_res,
                    error=pass_res,
                )

            email = email.lower()
            try:
                current_user = User.objects.get(email=email, deleted_at__isnull=True)
            except User.DoesNotExist as e:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                    error=UserErrorConst.USER_NOT_FOUND,
                )
            # Check if the device_token exists in the session
            try:
                # user_device = UserDevice.objects.get(user_id=current_user.id, device_id=device_id)
                # device_id = user_device.device_id
                UserDevice.objects.get(user_id=current_user.id, device_id=device_id)

            except UserDevice.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    success=False,
                    result={},
                    message=ErrorConst.NOT_AUTHORIZED,
                    error=ErrorConst.NOT_AUTHORIZED,
                )
            try:
                if check_password(new_password, current_user.password):
                    print("Same password")
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                        error=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                    )

                current_user.password = make_password(new_password)
                current_user.save()
                # Log out all previous devices for this user(email)

                # First blacklist all tokens and then delete all entries
                previous_sessions = UserDevice.objects.filter(user_id__email=email)
                previous_sessions.delete()
                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result={},
                    message=ErrorConst.PASSWORD_CHANGED,
                )
            except:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=True,
                    result={},
                    message="Error while saving user",
                    error="Error while saving user",
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class PasswordChange(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def patch(self, request):
        try:
            # Check Token missing or invalid
            current_user = request.cur_user
            data = request.data
            new_password = data.get("new_password")
            confirm_password = data.get("confirm_password")

            required_fields = {
                "New password": new_password,
                "Confirm password": confirm_password,
            }

            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            pass_res = CheckValidations.validate_password(new_password)
            if pass_res != True:  # If the password is invalid, return the error message
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=pass_res,
                    error=pass_res,
                )
                            

            

            try:
                user_data = User.objects.get(id=current_user.id)
            except User.DoesNotExist as e:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                    error=str(e),
                )

            if new_password != confirm_password:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=ErrorConst.CONFIRM_PASSWORD_NOT_MATCH_TO_NEW_PASSWORD,
                    error=ErrorConst.CONFIRM_PASSWORD_NOT_MATCH_TO_NEW_PASSWORD,
                )

            try:
                if check_password(new_password, user_data.password):
                    print("Same password")
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                        error=ErrorConst.NEW_PASSWORD_SAME_AS_OLD_PASSWORD,
                    )

                user_data.password = make_password(new_password)
                user_data.save()

                

                return json_response(
                    status_code=status.HTTP_201_CREATED,
                    success=True,
                    result={},
                    message=ErrorConst.PASSWORD_CHANGED,
                )
            except Exception as e:
                return json_response(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    success=False,
                    result={},
                    message=ErrorConst.SOMETHING_WENT_WRONG,
                    error=str(e),
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class UnverifyEmailAndPhone(APIView):
    authentication_classes = [APIKeyAuthentication]
    def post(self, request):

        try:
            data = request.data
            email = data.get("email")

            try:
                user_data = User.objects.get(email=email)
            except User.DoesNotExist as e:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                    error=str(e),
                )

            user_data.is_email_verified = False
            user_data.is_phone_verified = False
            user_data.save()

            return json_response(
                status_code=status.HTTP_200_OK,
                success=True,
                result={},
                message="Email and phone number unverified successfully",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


from rest_framework_simplejwt.exceptions import TokenError


class RefreshAccessToken(APIView):
    authentication_classes = [APIKeyAuthentication]
    def post(self, request):
        try:
            data = request.data
            refresh_token = data.get("refresh_token")

            # Check if the refresh token is provided
            if not refresh_token:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Refresh token is required",
                    error="Refresh token is missing",
                )

            try:
                # Validate the refresh token
                token = RefreshToken(refresh_token)

                # Extract user ID from the token payload
                user_id = token["user_id"]

                # Check the user's status in the database
                try:
                    user = User.objects.get(id=user_id)
                    if user.status != STATUS_CHOICES.ACTIVE:
                        return json_response(
                            status_code=status.HTTP_403_FORBIDDEN,
                            success=False,
                            result={},
                            message="User is inactive or blocked",
                            error="User is inactive or blocked",
                        )
                except User.DoesNotExist:
                    return json_response(
                        status_code=status.HTTP_404_NOT_FOUND,
                        success=False,
                        result={},
                        message="User not found",
                        error="User not found",
                    )

                # Generate a new access token
                new_access_token = str(token.access_token)

                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result={"access_token": new_access_token},
                    message="Access token refreshed successfully",
                )
            except TokenError as e:
                # Handle invalid or expired refresh token
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid or expired refresh token",
                    error=str(e),
                )

        except Exception as e:
            # Handle unexpected errors
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )
            
            
class DevicetokenUpdate(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def post(self, request):
        try:
            data = request.data
            device_token = data.get("device_token")
            device_id = data.get("device_id")
            device_type = data.get("device_type")
            os = data.get("os")
            user = request.cur_user

            try:
                device = UserDevice.objects.get(user_id=user.id, device_id=device_id)
                device.device_token = device_token 
                device.device_id = device_id
                device.device_type = device_type
                device.os = os
                device.save()
                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result={},
                    message="Device token updated successfully",
                )
            except UserDevice.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class GuardianView(APIView):
    authentication_classes=[APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def post(self, request):
        try:
            user = request.cur_user
            # status = request.query_params.get('',True)

            guardian_id = request.query_params.get('guardian_id', None)

            if guardian_id is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Guardian id is not found",
                    error="Guardian id is not found",
                )
            
            # Add validation to check whether both are family member or not
            try:
                FamilyMember.objects.get(Q(sender_id=user.id, receiver_id = guardian_id) | Q(sender_id=guardian_id, receiver_id = user.id)) 
            except FamilyMember.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Can't mark as guardian to non-family member",
                    error="Can't mark as guardian to non-family member",
                )

            # Add validation for maximum two guardian
            try:
                Guardians.objects.get(user_id=user.id, guardian_id=guardian_id)
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Already mark as guardian",
                    error="Already mark as guardian",
                )
            except Guardians.DoesNotExist:
                pass

            previous_guardians = Guardians.objects.filter(user_id=user.id).count()

            if previous_guardians == 2:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Can't make more guardians. Limit reached",
                    error="Can't make more guardians. Limit reached",
                )
            
            guardian_data = {
                'user_id': user.id,
                'guardian_id': guardian_id,
            }
            guardian_serializer = GuardiansSerializer(data=guardian_data)
            if guardian_serializer.is_valid():
                guardian_serializer.save()
                
                
                # Send notification to the guardian
                
            
                body = f"{user.fullname} has added you as a guardian."
                notification_data = {
                    "user_id": guardian_id,
                    "notification_type": NotificationType.INFORMATION,
                    "body": body,
                }
                notification_serializer = NotificationSerializer(data=notification_data)
                if notification_serializer.is_valid():
                    notification_serializer.save()
                    
                # push notification
                try:
                    user_device = UserDevice.objects.filter(user_id=guardian_id)
                    # .order_by('-updated_at').first()

                    for device in user_device:
                        device_token = device.device_token
                        message = body
                        run_notification(device_token, message)

                except:
                    pass
                
                device_tokens = UserDevice.objects.filter(user_id=guardian_id).values_list('device_token', flat=True)
            
                return json_response(
                    status_code=status.HTTP_201_CREATED,
                    success=True,
                    result={},
                    message="Guardian created successfully",
                    error="",
                ) 
            else:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Guardian not created successfully",
                    error="Guardian not created successfully",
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
        # try:
            user = request.cur_user
            # status = request.query_params.get('',True)

            guardian_id = request.query_params.get('guardian_id', None)

            if guardian_id is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Guardian id is not found",
                    error="Guardian id is not found",
                )

            try:
                guardian_data = Guardians.objects.get(user_id=user.id, guardian_id = guardian_id)

                guardian_data.delete()

                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=True,
                    result={},
                    message="Remove guardian successfully",
                    error="Remove guardian successfully",
                )
            except Guardians.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Not your guardian",
                    error="Not your guardian",
                )

        # except Exception as e:
        #     return json_response(
        #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        #         success=False,
        #         result={},
        #         message=ErrorConst.SOMETHING_WENT_WRONG,
        #         error=str(e),
        #     )


class ReportUserDeath(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def post(self, request):
        try:
            user = request.cur_user
            user_id = request.query_params.get('user_id', None)

            if user_id is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="User id is not found",
                    error="User id is not found",
                )
            
            try:
                user_data = User.objects.get(id=user_id)
                guardian_data = Guardians.objects.get(user_id=user_id, guardian_id=user.id)

                if not user_data.is_alive :
                    return json_response(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        success=False,
                        result={},
                        message="User is already dead",
                        error="User is already dead",
                    )
            
                user_data.is_alive = False
                user_data.save()

                # Get all upon_passing messages that are scheduled and due
                messages = Messages.objects.filter(
                    sender_id=user_id,
                    upon_passing=True,
                    scheduled_date_time__lte=timezone.now()
                )
                
                for message in messages:
                    # Get all receivers for this message
                    message_receivers = MessageReceivers.objects.filter(message_id=message.id)
                    print("message_receivers", message_receivers)
                    
                    for receiver in message_receivers:
                        body = f"{user_data.fullname} has left messages to be delivered to you"

                        # Create notification for each receiver
                        notification_data = {
                            "user_id": receiver.receiver_id.id,
                            "notification_type": NotificationType.NEW_MESSAGE,
                            "body": body,
                        }
                        
                        notification_serializer = NotificationSerializer(data=notification_data)
                        if notification_serializer.is_valid():
                            message.notification_sent = True
                            notification_serializer.save()

                        # Send push notification to all devices of the receiver
                        try:
                            user_devices = UserDevice.objects.filter(user_id=receiver.receiver_id.id)
                            for device in user_devices:
                                run_notification(device.device_token, body)
                        except Exception as e:
                            print(f"Push notification failed for user {receiver.receiver_id.id}: {str(e)}")
                            continue

                return json_response(
                    status_code=status.HTTP_200_OK,
                    success=False,
                    result={},
                    message="User death report successfully",
                    error="User death report successfully",
                )
            except User.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="User does not exist",
                    error="User does not exist",
                )
            except Guardians.DoesNotExist:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="You are not their guardian",
                    error="You are not their guardian",
                )


        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

