from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, APIException
from rest_framework import status
from utils.utilities import json_response
from .authenticate import TokenExpiredException

def custom_exception_handler(exc, context):
    # Call the default exception handler to get the standard error response
    print("Exception Handler called", str(exc))

    # Custom handling for PermissionDenied
    if isinstance(exc, PermissionDenied):
        return json_response(
            status_code=status.HTTP_403_FORBIDDEN,
            success=False,
            result={},
            message="Permission not granted",
            error=str(exc),
        )
    
    # Custom handling for AuthenticationFailed
    if isinstance(exc, AuthenticationFailed):
        return json_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            result={},
            message=str(exc),
            error=str(exc),
        )

    # Custom handling for TokenExpiredException
    if isinstance(exc, TokenExpiredException):
        return json_response(
            status_code=status.HTTP_401_UNAUTHORIZED,
            success=False,
            result={},
            message="Token has expired",
            error=str(exc),
        )

    # Custom handling for generic exceptions
    if isinstance(exc, Exception):
        return json_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            success=False,
            result={},
            message=str(exc),
            error=str(exc),
        )

    # Return the standard response
    return None
