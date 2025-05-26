"""
ASGI config for localoop project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
import chat.routing  # Import your routing (where you define WebSocket URL routing)
from middleware.async_authenticate import TokenAuthMiddleware, TokenKeyMiddleware

# Set the DJANGO_SETTINGS_MODULE to use your settings file
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alyfe.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),  # Handles HTTP traffic
    "websocket": TokenKeyMiddleware(
        TokenAuthMiddleware(
            URLRouter(
                chat.routing.websocket_urlpatterns  # WebSocket routing
            )
        )
    ),
    # "websocket": URLRouter(
    #     social.routing.websocket_urlpatterns  # WebSocket routing
    # ),
})
