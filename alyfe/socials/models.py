from django.db import models
from users.models import User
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
    WIFE = 'wife', 'Wife',
    UNCLE = 'uncle', 'Uncle'
    AUNT = 'aunt', 'Aunt'
    GRANDFATHER = 'grandfather', 'Grandfather'
    GRANDMOTHER = 'grandmother', 'Grandmother'
    OTHER = 'other', 'Other'

class Status(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ACCEPTED = 'accepted', 'Accepted'
    REJECTED = 'rejected', 'Rejected'

class FamilyMember(common_model):
    sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id')
    receiver_mail= models.EmailField()
    relation = models.CharField(choices=Relation.choices)
    custom_relation = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(choices=Status.choices, default=Status.PENDING)

    class Meta:
        db_table = 'family_member'
        ordering = ['-created_at']
        unique_together = ('sender_id', 'receiver_mail')


class EventType(models.TextChoices):
    BIRTHDAY = 'birthday', 'Birthday'
    WEDDING = 'wedding', 'Wedding'
    ANNIVERSARY = 'anniversary', 'Anniversary'
    BIRTH_OF_A_CHILD = 'birth_of_a_child', 'Birth of a Child'
    HIGH_SCHOOL_GRADUATION = 'high_school_graduation', 'High School Graduation'
    UNIVERSITY_GRADUATION = 'university_graduation', 'University Graduation'
    FIRST_JOB = 'first_job', 'First Job'
    ENGAGEMENT = 'engagement', 'Engagement'
    JOB_PROMOTION = 'job_promotion', 'Job Promotion'
    SPORTS_ACHIEVEMENT = 'sports_achievement', 'Sports Achievement'
    FIRST_APARTMENT = 'first_apartment', 'First Apartment'
    FIRST_HOME_PURCHASE = 'first_home_purchase', 'First Home Purchase'
    GOING_TO_COLLEGE = 'going_to_college', 'Going to College'
    BECOMING_A_PARENT = 'becoming_a_parent', 'Becoming a Parent'


class Messages(common_model):
    sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id')
    title = models.CharField(max_length=100)
    desc = models.TextField()
    event_type = models.CharField(choices=EventType.choices)
    media_url = models.JSONField(null=True, blank=True)
    scheduled_date_time = models.DateTimeField()
    on_date = models.BooleanField(default=True)
    upon_passing = models.BooleanField(default=False)

    class Meta:
        db_table = 'messages'
        ordering = ['-created_at']


class MessageReceivers(common_model):
    message_id = models.ForeignKey(Messages, on_delete=models.CASCADE, db_column='message_id')
    receiver_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column = 'receiver_id')

    class Meta:
        db_table = 'message_receivers'
        ordering = ['-created_at']


# class NotificationType(models.TextChoices):
#     FRIEND_REQUEST = 'friend-request'
#     NEW_MESSAGE = 'new-message'
#     MESSAGE_UNLOCKED = 'message-unlocked'


# class Notification(common_model):
    # user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column = 'user-id')
    # notification_type = models.CharField(choices=NotificationType.choices)
    # body = models.TextField()


# subscription model

# class SubscriptionPlans(common_model):

#     plan_type = models.CharField(max_length=50)
#     plan_price = models.DecimalField(max_digits=4, decimal_places=2)
#     plan_duration = models.IntegerField()

#     class Meta:
#         db_table = 'subscription_plans'
#         ordering = ['-created_at']


# class SUBS_STATUS_CHOICES(models.TextChoices):
#     ACTIVE = 'active', 'Active'
#     EXPIRED = 'expired', 'Expired'
#     CANCELED = 'canceled', 'Canceled'

# class Subscriptions(common_model):

#     user_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id')
#     plan_id = models.ForeignKey(SubscriptionPlans, on_delete=models.CASCADE, db_column='plan_id')
#     start_date = models.DateTimeField()
#     end_date = models.DateTimeField()
#     status = models.CharField(max_length=20, choices=SUBS_STATUS_CHOICES)

#     class Meta:
#             db_table = 'subscriptions'
#             ordering = ['-created_at']
