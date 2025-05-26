# myapp/management/commands/my_cron_job.py
from django.core.management.base import BaseCommand
from utils.utilities import run_notification
from django.utils import timezone
from socials.models import *
from socials.serializers import *
from django.db.models import Q
<<<<<<< Updated upstream

=======
>>>>>>> Stashed changes

class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        # Put your cron job logic here
        self.stdout.write("Running cron job...")

        current_date_time = timezone.now()
        print(current_date_time)
        # current_date = current_date_time.date()  # Current date (without time)
        # current_hour = current_date_time.hour  # Current hour
<<<<<<< Updated upstream
=======
    
        # message = Messages.objects.filter(scheduled_date_time__lte=current_date_time, notification_sent= False)
        message = Messages.objects.filter(scheduled_date_time__lte=current_date_time, notification_sent= False).filter(Q(upon_passing=False) | Q(Q(upon_passing=True) & Q(sender_id__is_alive=False)))
>>>>>>> Stashed changes

        # message = Messages.objects.filter(scheduled_date_time__lte=current_date_time, notification_sent= False)
        message = Messages.objects.filter(
            scheduled_date_time__lte=current_date_time, notification_sent=False
        ).filter(
            Q(upon_passing=False)
            | Q(Q(upon_passing=True) & Q(sender_id__is_alive=False))
        )
        if message.exists():
            message_ids = message.values_list("id", flat=True)
            message_receiver = MessageReceivers.objects.filter(
                message_id__in=message_ids
            )

            receiver_ids = message_receiver.values_list("receiver_id", flat=True)

            user_device = UserDevice.objects.filter(user_id__in=receiver_ids)

            body = "Great news! The message has been unlocked for you. Tap to view now."

            for receiver in receiver_ids:
                notification_data = {
                    "user_id": receiver,
                    "notification_type": NotificationType.MESSAGE_UNLOCKED,
                    "body": body,
                }
                notification_serializer = NotificationSerializer(data=notification_data)
                if notification_serializer.is_valid():
                    notification_serializer.save()

            if user_device.exists():
                for device in user_device:
                    device_token = device.device_token
                    run_notification(device_token, message=body)

            message.update(notification_sent=True)

        else:
            self.stdout.write("No messages scheduled for this hour.")

        self.stdout.write("Cron job completed!")


# 59 * * * * /home/user/alyfe12-3/alyfe-python-backend/venv/bin/python /home/user/alyfe12-3/alyfe-python-backend/alyfe/manage.py my_cron_job
# 59 * * * * /home/ubuntu/alyfe-python-backend/venv/bin/python /home/ubuntu/alyfe-python-backend/alyfe/manage.py my_cron_job
