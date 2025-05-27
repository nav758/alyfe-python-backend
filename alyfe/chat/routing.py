from django.urls import path
from . import consumers

# Define WebSocket routing
websocket_urlpatterns = [
    # path('ws/chat/<str:user_id>/', consumers.ChatConsumer.as_asgi()),
    path('ws/chat/', consumers.ChatConsumer.as_asgi()),
]
