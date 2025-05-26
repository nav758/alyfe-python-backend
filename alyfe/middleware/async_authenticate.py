from rest_framework_simplejwt.authentication import JWTAuthentication
from asgiref.sync import sync_to_async
from dotenv import load_dotenv
import os
import urllib.parse

load_dotenv()

# @sync_to_async
def get_user_from_token(token):
    jwt_object = JWTAuthentication()
    validated_token = jwt_object.get_validated_token(token)
    return jwt_object.get_user(validated_token)

class TokenAuthMiddleware:
    """
    ASGI middleware for token authentication in Django Channels.
    """

    def __init__(self, app):
        self.app = app  # This is the inner ASGI application

    async def __call__(self, scope, receive, send):
        
        # headers = dict(scope.get("headers", []))
        # token_header = headers.get(b'authorization')

        query_string = scope['query_string'].decode()
        # print("Query TSirng",query_string)
        query_params = urllib.parse.parse_qs(query_string)

        token_header = query_params.get('token', [None])[0]
        # print("Token", token_header)

        if token_header:
            try:
                # token_key = token_header.decode().split()[1]
                token_key = token_header.split()[1]
                current_user = await sync_to_async(get_user_from_token)(token_key)
                scope['user'] = current_user
            except Exception as e:
                print("Incorrect token", e)
                await self._reject(send, "Invalid token")
                return
        else:
            print("Token not found")
            await self._reject(send, "Token not found")
            return

        return await self.app(scope, receive, send)

    # Can make a new api for token checking and then show custom error message if token is not found or invalid
    async def _reject(self, send, message):
        print("Connection closed")
        await send({
            "type": "websocket.close",
            "code": 4003,  # 4003 = custom code for "unauthorized"
            "error": message,
        })
        
        
class TokenKeyMiddleware:
    """
    ASGI middleware for token authentication in Django Channels.
    """

    def __init__(self, app):
        self.app = app  # This is the inner ASGI application

    async def __call__(self, scope, receive, send):
        
        # headers = dict(scope.get("headers", []))
        # api_header = headers.get(b'x-api-key')

        query_string = scope['query_string'].decode()
        # print("Query TSirng",query_string)
        query_params = urllib.parse.parse_qs(query_string)

        api_header = query_params.get('api_key', [None])[0]
        # print("Api key", api_header)


        if api_header:
            # api_key = api_header.decode().split()[0]
            api_key = api_header
            if api_key != os.getenv('X-API-KEY'):
                await self._reject(send)
                return
        else:
            await self._reject(send)
            return

        return await self.app(scope, receive, send)

    # Add custom message and status codes for all cases
    async def _reject(self, send):
        print("Connection closed")
        await send({
            "type": "websocket.close",
            "code": 4003,  # 4003 = custom code for "unauthorized"
        })
        
