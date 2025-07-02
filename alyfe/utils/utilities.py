from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
import time
from rest_framework import status
import re
from datetime import datetime
from django.core.exceptions import ValidationError
from datetime import datetime
from aioapns import APNs, NotificationRequest, PushType
import asyncio
import os


def json_response(status_code, success=True, result={}, message="", error=None):
    
    
    return Response({
        "success": success,
        "status": status_code,
        "result": result,
        "message": message,
        "error": error,
        "time": get_timestamp(),
    }, status=status_code)


def get_tokens(data):
    refreshToken = RefreshToken.for_user(data)
    accessToken = refreshToken.access_token
    return {
        "refresh_token": str(refreshToken),
        "access_token": str(accessToken)
    }


def get_timestamp():
    timestamp = int(time.time() * 1000)
    return timestamp

def get_format_date(value):
    print("Hello", type(value))
    if isinstance(value, datetime):
        print(value)
    #   "cteated_at": add_on_item.created_at.strftime('%d/%m/%Y'),
    return value.strftime('%d/%m/%Y')


class CheckValidations:
    def check_missing_fields(required_fields):
        missing_fields = [key for key,
                        value in required_fields.items() if value is None]
        if missing_fields:
            return json_response(status_code=status.HTTP_400_BAD_REQUEST, success=False, result={}, message=f"Missing Fields : {', '.join(missing_fields)}", error=f"Missing Fields : {', '.join(missing_fields)}")

    def validate_email(email):
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return False
        return True
    
    def validate_phone(phone_no):
        phone_pattern = re.compile(r"^\+?[0-9]{1,15}$")  # Supports optional + and 1-15 digits
        return bool(phone_pattern.match(phone_no))

    # def validate_password(value):
    #     regex = r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
    #     if not re.match(regex, value):
    #         return False
    #     return True

    def validate_password(password):
    # Minimum length 8 characters
        if len(password) < 8:
            # raise ValidationError("Password must be at least 8 characters long.")
            return "Password must be at least 8 characters long."
        
        # At least one uppercase letter
        if not re.search(r'[A-Z]', password):
            return "Password must contain at least one uppercase letter."
        
        # At least one lowercase letter
        if not re.search(r'[a-z]', password):
            return "Password must contain at least one lowercase letter."
        
        # At least one digit
        if not re.search(r'\d', password):
            return "Password must contain at least one digit."
        
        # At least one special character (e.g., @, #, $, etc.)
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return "Password must contain at least one special character."

        return True

    def validate_role(role):
        return True

    def check_status(status):
        print("Status : ", status)
        return True


def generate_random_password():
    return "Admin@12321"



def format_date(timestamp):

    date_str = timestamp[0:10]
    print("date", date_str)
    
    dt_object = datetime.strptime(date_str, "%Y-%m-%d")
    print("dateobj", dt_object)
    
    formatted_date = dt_object.strftime("%b %d, %Y")
    return formatted_date



# import asyncio
# import os
# from aioapns import APNs, NotificationRequest, PushType

# Use print statements instead of logging

async def send_apns_notification(device_token, message):
    try:
        # Initialize the APNs client with the .p8 key
        apns_client = APNs(
            key=str(os.getenv('P8_FILE_PATH')),  # Convert to string if needed
            key_id=os.getenv('KEY_ID'),
            team_id=os.getenv('TEAM_ID'),
            topic=os.getenv('BUNDLE_ID'),
            use_sandbox=False  # Set to False for production
        )

        print("APNs client initialized successfully.")

        # Create the notification request
        request = NotificationRequest(
            device_token=device_token,
            message={
                "aps": {
                    "alert": message,
                    "badge": 1,
                    "sound": "default"
                }
            },
            push_type=PushType.ALERT
        )
        print("device_token:", device_token)
        print("Sending APNs notification...")

        # Send the notification
        await apns_client.send_notification(request)

        print("Notification sent successfully.")
    except Exception as e:
        print(f"Failed to send notification: {e}")

# Run the async function
def run_notification(device_token, message):
    try:
        # Check if the current thread has an event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            # Create a new event loop for the current thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        # Run the async function in the event loop
        loop.run_until_complete(send_apns_notification(device_token, message))
    except Exception as e:
        print(f"Error running notification: {e}")
