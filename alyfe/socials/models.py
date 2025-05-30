from django.db import models
from users.models import User, UserDevice
from utils.common_model import common_model

# Create your models here.

class Relation(models.TextChoices):
    FATHER = 'father', 'Father'
    MOTHER = 'mother', 'Mother'
    SON = 'son', 'Son'
    DAUGHTER = 'daughter', 'Daughter'
    BROTHER = 'brother', 'Brother'
    SISTER = 'sister', 'Sister'
    HUSBAND = 'husband', 'Husband'
    WIFE = 'wife', 'Wife'
    UNCLE = 'uncle', 'Uncle'
    AUNT = 'aunt', 'Aunt'
    GRANDFATHER = 'grand father', 'Grandfather'
    GRANDMOTHER = 'grand mother', 'Grandmother'
    SISTER_IN_LAW = 'sister-in-law', 'Sister-in-law'
    BROTHER_IN_LAW = 'brother-in-law', 'Brother-in-law'
    FRIEND = 'friend', 'Friend'
    OTHER = 'other', 'Other'

class Status(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ACCEPTED = 'accepted', 'Accepted'
    REJECTED = 'rejected', 'Rejected'


class MESSAGE_TYPE(models.TextChoices):
    POST = 'post', 'Post'
    ALBUM = 'album', 'Album'

class FamilyMember(common_model):
    sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id',related_name='sent_family_requests')
    receiver_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='receiver_id',related_name='received_family_requests', null=True, blank=True)
    receiver_mail= models.EmailField(null=True, blank=True)
    sender_relation = models.CharField(choices=Relation.choices, null=True, blank=True)
    receiver_relation = models.CharField(choices=Relation.choices, null=True, blank=True)
    status = models.CharField(choices=Status.choices, default=Status.PENDING)

    class Meta:
        db_table = 'family_member'
        ordering = ['-created_at']
        unique_together = ('sender_id', 'receiver_mail')


class EventType(models.TextChoices):
    BIRTHDAY = 'birthday', 'Birthday'
    WEDDING = 'wedding', 'Wedding'
    ANNIVERSARY = 'anniversary', 'Anniversary'
    BIRTH_OF_A_CHILD = 'birth of a child', 'Birth of a Child'
    HIGH_SCHOOL_GRADUATION = 'high school graduation', 'High School Graduation'
    UNIVERSITY_GRADUATION = 'university graduation', 'University Graduation'
    FIRST_JOB = 'first job', 'First Job'
    ENGAGEMENT = 'engagement', 'Engagement'
    JOB_PROMOTION = 'job promotion', 'Job Promotion'
    SPORTS_ACHIEVEMENT = 'sports achievement', 'Sports Achievement'
    FIRST_APARTMENT = 'first apartment', 'First Apartment'
    FIRST_HOME_PURCHASE = 'first home purchase', 'First Home Purchase'
    GOING_TO_COLLEGE = 'going to college', 'Going to College'
    BECOMING_A_PARENT = 'becoming a parent', 'Becoming a Parent'


class Messages(common_model):
    sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id')
    title = models.CharField(max_length=100)
    desc = models.TextField()
    event_type = models.CharField(choices=EventType.choices)
    media_url = models.JSONField(null=True, blank=True)
    message_type = models.CharField(choices=MESSAGE_TYPE.choices,null=True, blank=True, default=MESSAGE_TYPE.POST)
    music_track = models.JSONField(null=True, blank=True)
    scheduled_date_time = models.DateTimeField()
    notification_sent = models.BooleanField(default=False)
    on_date = models.BooleanField(default=True)
    upon_passing = models.BooleanField(default=False)
    is_downloadable = models.BooleanField(default=False)
    thumbnail_url = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'messages'
        ordering = ['-created_at']


class MessageReceivers(common_model):
    message_id = models.ForeignKey(Messages, on_delete=models.CASCADE, db_column='message_id')
    receiver_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column = 'receiver_id')

    class Meta:
        db_table = 'message_receivers'
        ordering = ['-created_at']


class NotificationType(models.TextChoices):
    INVITE = 'invite'
    NEW_MESSAGE = 'new message'
    MESSAGE_UNLOCKED = 'message unlocked'
    INFORMATION = 'information'


class Notifications(common_model):
    user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column = 'user_id', null=True, blank=True, related_name='received_notifications')
    user_email = models.EmailField(null=True, blank=True)
    sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id', null=True, blank=True, related_name='sent_notifications')
    notification_type = models.CharField(choices=NotificationType.choices)
    body = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

