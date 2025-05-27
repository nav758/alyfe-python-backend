import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alyfe.settings')
django.setup()
"""
ASGI config for localoop project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/asgi/
"""
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
import chat.routing  # Import your routing (where you define WebSocket URL routing)
from middleware.async_authenticate import TokenAuthMiddleware, TokenKeyMiddleware


django_application = get_asgi_application()
# Set the DJANGO_SETTINGS_MODULE to use your settings file

application = ProtocolTypeRouter({
    "http": django_application,  # Handles HTTP traffic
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
