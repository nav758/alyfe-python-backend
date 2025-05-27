from django.db import models
from users.models import User, UserDevice
from utils.common_model import common_model
# Create your models here.

class MEDIA_TYPE_CHOICES(models.TextChoices):
    IMAGE = 'image', 'Image'
    VIDEO = 'video','Video'
    AUDIO= 'audio','Audio'
    GIF= 'gif','Gif'
    DOC= 'doc','Doc'

class MESSAGE_TYPE_CHOICES(models.TextChoices):
    MEDIA = 'media', 'Media'
    LOCATION = 'location','Location'
    TEXT= 'text','Text'
    CONTACT= 'contact','Contact'

class MESSAGE_DELIVERY_TYPE_CHOICES(models.TextChoices):
    READ = 'read', 'Read'
    DELIVERED = 'delivered','Delivered'


class ChatRoom(common_model):
    name = models.CharField(max_length=255, unique=True, blank=True, null=True)
    is_group_chat = models.BooleanField(default=False)
    group_icon = models.URLField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    participants = models.ManyToManyField(
        User,
        through='ChatParticipant',
        related_name='chat_rooms'
    )
    last_message = models.ForeignKey('ChatMessage', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return self.name or f"ChatRoom-{self.pk}"
    
class ChatParticipant(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    chatroom = models.ForeignKey(ChatRoom, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=[('admin', 'Admin'), ('member', 'Member')], default="member")


class ChatMessage(common_model):
    room = models.ForeignKey(ChatRoom, related_name='messages', on_delete=models.CASCADE)
    sender = models.ForeignKey(User, related_name='sent_messages', on_delete=models.CASCADE)
    message = models.TextField(blank=True, null=True)
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPE_CHOICES, blank=True, null=True)
    location_latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    location_longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    contact_name = models.CharField(max_length=255, blank=True, null=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    delivery_status = models.ManyToManyField(
        User,
        through='MessageDeliveryStatus',
        related_name='delivered_messages'
    )

    # def __str__(self):
    #     return f"Message by {self.sender.username} in {self.room.name} at {self.timestamp}"

class MessageMedia(common_model):
    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, related_name='messages_media')
    media_url = models.JSONField(blank=True, null=True)  
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES, blank=True, null=True)

class MessageDeliveryStatus(common_model):
    message = models.ForeignKey(ChatMessage, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(choices=MESSAGE_DELIVERY_TYPE_CHOICES, null=True, blank=True)

    class Meta:
        unique_together = ('message', 'user')

    def __str__(self):
        status = "Delivered" if self.delivered_at else "Sent"
        if self.read_at:
            status = "Read"
        return f"Message '{self.message_id}' status for user '{self.user.username}': {status}"

