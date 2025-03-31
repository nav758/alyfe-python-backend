from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework import status
from utils.utilities import CheckValidations, json_response, format_date
from utils.constantsMessages import UserErrorConst, ErrorConst, SocialConst
from django.core.mail import send_mail
from middleware.authenticate import APIKeyAuthentication, TokenAuthentication
from .models import *
from .serializers import *
from django.db import transaction
from django.utils import timezone
from django.core.paginator import Paginator
import os
from subscription_app.models import Subscriptions
# from pushjack import APNSClient
# from pushjack import APNSMessage
# from pushjack import APNSClient, APNSMessage


# Create your views here.


def accept_request(email):
    try:
        try:
            members = FamilyMember.objects.filter(
                receiver_mail=email, status=Status.PENDING
            )
            with transaction.atomic():
                members.update(status=Status.ACCEPTED)
        except FamilyMember.DoesNotExist:
            pass

    except Exception as e:
        return json_response(
            success=False,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=ErrorConst.SOMETHING_WENT_WRONG,
            error=str(e),
        )


class InviteMemberView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def post(self, request):
        try:
            user = request.cur_user
            receiver_mail = request.data.get("receiver_mail")
            relation = request.data.get("relation")
            custom_relation = request.data.get("custom_relation", None)

            required_fields = {
                "receiver_mail": receiver_mail, "relation": relation}

            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            if not CheckValidations.validate_email(receiver_mail):
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=ErrorConst.INVALID_EMAIL,
                    error=ErrorConst.INVALID_EMAIL,
                )

            if receiver_mail == user.email:
                return json_response(success=False, status_code=status.HTTP_400_BAD_REQUEST, message=SocialConst.CANT_INVITE_YOURSELF, error=SocialConst.CANT_INVITE_YOURSELF)

            if FamilyMember.objects.filter(
                sender_id=user.id, receiver_mail=receiver_mail
            ).exists():
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=SocialConst.INVITATION_ALREADY_SENT,
                    error=SocialConst.INVITATION_ALREADY_SENT,
                )

            member_status = Status.PENDING
            try:
                member = User.objects.get(email=receiver_mail)
                member_status = Status.ACCEPTED

                body = "Someone just sent you a friend request, Please check your email inbox."
                notification_data = {
                    "user_id": member.id,
                    "notification_type": NotificationType.REQUEST,
                    "body": body,
                }
                notification_serializer = NotificationSerializer(
                    data=notification_data)
                if notification_serializer.is_valid():
                    notification_serializer.save()

            except User.DoesNotExist:
                pass

            member_data = {
                "sender_id": user.id,
                "receiver_mail": receiver_mail,
                "relation": relation,
                "custom_relation": custom_relation,
                "status": member_status,
            }

            member_serializer = FamilyMemberSerializer(data=member_data)
            if member_serializer.is_valid():
                member_serializer.save()

                send_mail(
                    subject="invitation link",
                    message=f"link-",
                    from_email="shivam.kushwaha@appventurez.com",
                    recipient_list=[receiver_mail],
                )

            else:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=member_serializer.errors,
                    error=ErrorConst.MISSING_PARAMETER,
                )

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.INVITATION_SENT,
                result=member_serializer.data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

            # member_exists = FamilyMember.objects.filter(sender_id=user.id, receiver_mail=receiver_mail).exists()
            # if member_exists:
            #     return json_response(success=False, status_code=status.HTTP_400_BAD_REQUEST, message='The invitation has already been sent', error='The invitation has already been sent')


class MemberView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user = request.cur_user
            print(user)
            member_queryset = FamilyMember.objects.filter(
                sender_id=user.id, status=Status.ACCEPTED
            )

            if not member_queryset.exists():
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                    result=[]
                )

            member_serializer = FamilyMemberSerializer(
                member_queryset, many=True)
            member_data = member_serializer.data

            emails = [member["receiver_mail"]
                    for member in member_data if member["receiver_mail"]]
            users = User.objects.filter(
                email__in=emails, status='active', deleted_at=None)

            user_dict = {user.email: user for user in users}

            member_data = [
                member for member in member_data
                if user_dict.get(member.get("receiver_mail"))
            ]

            for member in member_data:
                email = member.get("receiver_mail")
                if not email:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_404_NOT_FOUND,
                        message="receiver_mail not found",
                        error="receiver_mail not found",
                    )

                receiver_user = User.objects.get(email=email)

                user = user_dict.get(email)
                if not user:
                    member_data.remove(member)
                    continue

                member["receiver_id"] = receiver_user.id
                member["profile_pic_url"] = receiver_user.profile_pic_url
                member["fullname"] = receiver_user.fullname
                member.pop("receiver_mail", None)
                
            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MEMBERS_FETCHED,
                result=member_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MemberByIdView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def delete(self, request, id):

        try:
            user = request.cur_user

            try:
                member = FamilyMember.objects.get(pk=id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                    error=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                )

            if member.sender_id.id != user.id:
                return json_response(success=False, status_code=status.HTTP_401_UNAUTHORIZED, message=SocialConst.CANNOT_DELETE_MEMBER, error=SocialConst.CANNOT_DELETE_MEMBER)

            receiver_email = member.receiver_mail

            member.delete()

            receiver_user = User.objects.get(email=receiver_email)

            message_receiver = MessageReceivers.objects.filter(
                message_id__sender_id=user.id,
                receiver_id=receiver_user.id
            )
            print(message_receiver)
            if message_receiver.exists():
                message_receiver.delete()
                pass

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MEMBER_DELETED,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


def delete_member(email):
    try:
        try:
            members = FamilyMember.objects.filter(receiver_mail=email)
            members.delete()
            # bulk_delete()
        except:
            pass
    except Exception as e:
        return json_response(
            success=False,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=ErrorConst.SOMETHING_WENT_WRONG,
            error=str(e),
        )

# from django.db import models
# from django.contrib.auth.models import User

# class Messages(models.Model):
#     sender_id = models.ForeignKey(User, on_delete=models.CASCADE, db_column='sender_id')
#     title = models.CharField(max_length=100)
#     desc = models.TextField()
#     event_type = models.CharField(choices=EventType.choices)
#     media_url = models.JSONField(null=True, blank=True)  # JSONField for media URL
#     scheduled_date_time = models.DateTimeField()
#     on_date = models.BooleanField(default=True)
#     upon_passing = models.BooleanField(default=False)

#     class Meta:
#         db_table = 'messages'
#         ordering = ['-created_at']


# from rest_framework import serializers
# from .models import Messages

# class MediaURLValidator(serializers.JSONField):
#     def to_internal_value(self, data):
#         # Ensure that 'data' is a list of dictionaries with specific fields
#         if isinstance(data, list):
#             for item in data:
#                 if not isinstance(item, dict):
#                     raise serializers.ValidationError("Each item in media_url must be a dictionary.")
#                 if 'url' not in item:
#                     raise serializers.ValidationError("Each item in media_url must contain a 'url' key.")
#                 if 'type' not in item:
#                     raise serializers.ValidationError("Each item in media_url must contain a 'type' key.")
#                 if 'size' not in item:
#                     raise serializers.ValidationError("Each item in media_url must contain a 'size' key.")
#         else:
#             raise serializers.ValidationError("media_url must be a list.")

#         return super().to_internal_value(data)


# class MessagesSerializer(serializers.ModelSerializer):
#     media_url = MediaURLValidator(required=False, allow_null=True)

#     class Meta:
#         model = Messages
#         fields = ['sender_id', 'title', 'desc', 'event_type', 'media_url', 'scheduled_date_time', 'on_date', 'upon_passing']

#     def validate_scheduled_date_time(self, value):
#         if value <= datetime.now():
#             raise serializers.ValidationError("scheduled_date_time must be in the future.")
#         return value


class MessageView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user = request.cur_user

            page_number = request.query_params.get('page', 1)
            page_size = int(request.query_params.get('page_size', 20))

            message = Messages.objects.filter(
                sender_id=user.id
            )

            if not message.exists():
                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 0,
                }

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.NO_MESSAGES,
                    error=SocialConst.NO_MESSAGES,
                    result=result_data
                )

            paginator = Paginator(message, page_size)
            page = paginator.get_page(page_number)

            message_serializer = MessageSerializer(page, many=True)

            for item in message_serializer.data:

                message_receiver = MessageReceivers.objects.filter(
                    message_id=item["id"]
                )

                if message_receiver:
                    message_receiver_serializer = MessageReceiversSerializer(
                        message_receiver, many=True
                    )

                    for receiver in message_receiver_serializer.data:
                        receiver_id = receiver["receiver_id"]
                        if not receiver_id:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_400_BAD_REQUEST,
                                message="receiver_id is missing",
                                error="receiver_id is missing",
                            )

                        try:
                            receiver_user = User.objects.get(id=receiver_id)
                        except User.DoesNotExist:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=SocialConst.RECEIVER_NOT_FOUND,
                                error=SocialConst.RECEIVER_NOT_FOUND,
                            )

                        try:
                            member = FamilyMember.objects.get(
                                sender_id=user.id, receiver_mail=receiver_user.email
                            )
                        except FamilyMember.DoesNotExist:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=SocialConst.RELATION_NOT_FOUND,
                                error=SocialConst.RELATION_NOT_FOUND,
                            )

                        receiver["profile_pic_url"] = receiver_user.profile_pic_url
                        receiver["fullname"] = receiver_user.fullname
                        receiver["relation"] = member.relation
                        receiver.pop("receiver_mail", None)

                    item["receivers"] = message_receiver_serializer.data

                    item.pop("on_date", None)
                    item.pop("sender_id", None)
                    # item.pop('media_url', None)

            # pagination_metadata = {
            # 'page_size': page_size,
            # 'next_page': page.has_next(),
            # 'previous_page': page.has_previous()
            # }

            result_data = {
                "rows": message_serializer.data,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="messages fetched",
                result=result_data,
                # pagination = pagination_metadata
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def post(self, request):
        try:
            with transaction.atomic():
                user = request.cur_user
                print(user)
                print(user.id)
                title = request.data.get("title")
                desc = request.data.get("desc")
                event_type = request.data.get("event_type")
                media_url = request.data.get("media_url")
                scheduled_date_time = request.data.get("scheduled_date_time")
                on_date = request.data.get("on_date")
                upon_passing = request.data.get("upon_passing")
                message_receivers = request.data.get("message_receivers", None)
                
                subscription = Subscriptions.objects.exclude(status="pending").filter(user_id=user.id).first()
                messages_count = Messages.objects.filter(sender_id=user.id).count()
                if messages_count >= 3 and ((subscription is not None and subscription.status != "active") or subscription is None):
                    return json_response(
                        success=False,
                        status_code=status.HTTP_200_OK,
                        message=SocialConst.SUBSCRIPTION_REQUIRED_FOR_MESSAGE_CREATION,
                        error=SocialConst.SUBSCRIPTION_REQUIRED_FOR_MESSAGE_CREATION,
                    )

                required_fields = {
                    "title": title,
                    "desc": desc,
                    "event_type": event_type,
                    # "media_url": media_url,
                    "scheduled_date_time": scheduled_date_time,
                    # "on_date": on_date,
                    # "upon_passing": upon_passing,
                    # "message_receivers": message_receivers,
                }

                if validation_response := CheckValidations.check_missing_fields(
                    required_fields=required_fields
                ):
                    return validation_response

                # if scheduled_date_time:
                #     try:
                #         scheduled_dt = datetime.strptime(scheduled_date_time, "%Y-%m-%dT%H:%M:%S")
                #         if scheduled_dt <= datetime.now():
                #             return json_response(
                #                 success=False,
                #                 status_code=status.HTTP_400_BAD_REQUEST,
                #                 message="Invalid scheduled date/time",
                #                 error="scheduled_date_time must be in the future"
                #             )
                #     except ValueError:
                #         return json_response(
                #             success=False,
                #             status_code=status.HTTP_400_BAD_REQUEST,
                #             message="Invalid date format",
                #             error="scheduled_date_time should be in the format 'YYYY-MM-DDTHH:MM:SS'"
                #         )

                message_data = {
                    "sender_id": user.id,
                    "title": title,
                    "desc": desc,
                    "event_type": event_type,
                    "media_url": media_url,
                    "scheduled_date_time": scheduled_date_time,
                }

                # if not message_receivers:
                #     return json_response(
                #         success=False,
                #         status_code=status.HTTP_400_BAD_REQUEST,
                #         message="message_receivers is required and cannot be empty",
                #         error="message_receivers must contain at least one receiver",
                #     )

                if message_receivers:
                    for receiver in message_receivers:

                        receiver_id = receiver.get("receiver_id")

                        if not receiver_id:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_400_BAD_REQUEST,
                                message="receiver_id is missing",
                                error="receiver_id is missing",
                            )

                        try:
                            receiver_user = User.objects.get(id=receiver_id)
                        except:
                            return json_response(success=False, status_code=status.HTTP_404_NOT_FOUND, message=SocialConst.RECEIVER_NOT_FOUND, error=SocialConst.RECEIVER_NOT_FOUND)

                        try:
                            member = FamilyMember.objects.get(
                                sender_id=user.id, receiver_mail=receiver_user.email)
                        except:
                            return json_response(success=False, status_code=status.HTTP_404_NOT_FOUND, message=f"Receiver {receiver_user.fullname} is not a family member", error=f"Receiver {receiver_user.fullname} is not a family member")

                message_serializer = MessageSerializer(data=message_data)
                if message_serializer.is_valid():
                    message_serializer.save()

                    message_id = message_serializer.data.get("id")

                    if message_receivers:

                        formatted_date = format_date(scheduled_date_time)

                        for receiver in message_receivers:
                            # receiver_id = receiver["receiver_id"]
                            receivers_id = receiver.get("receiver_id")

                            receiver_data = {
                                "receiver_id": receivers_id,
                                "message_id": message_id,
                            }

                            message_receiver_serializer = MessageReceiversSerializer(
                                data=receiver_data
                            )

                            if message_receiver_serializer.is_valid():
                                message_receiver_serializer.save()

                                receiver_user = User.objects.get(
                                    id=receiver_id)

                                message = f"Hey, {user.fullname} has sent you a new message. This will be unlocked on {formatted_date}"

                                notification_data = {
                                    "user_id": receiver_user.id,
                                    "notification_type": NotificationType.NEW_MESSAGE,
                                    "body": message,
                                }
                                notification_serializer = NotificationSerializer(
                                    data=notification_data)
                                if notification_serializer.is_valid():
                                    notification_serializer.save()

                            else:
                                return json_response(
                                    success=False,
                                    status_code=status.HTTP_400_BAD_REQUEST,
                                    message=message_receiver_serializer.errors,
                                    error=message_receiver_serializer.errors,
                                )

                    return json_response(
                        success=True,
                        status_code=status.HTTP_201_CREATED,
                        message=SocialConst.MESSAGE_CREATED,
                        result=message_serializer.data,
                    )
                else:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message=message_serializer.errors,
                        error=message_serializer.errors,
                    )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MessageViewById(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request, id):
        try:
            user = request.cur_user
            try:
                message = Messages.objects.get(pk=id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.NO_MESSAGES,
                    error=SocialConst.NO_MESSAGES,
                )

            message_serializer = MessageSerializer(message)

            message_receiver = MessageReceivers.objects.filter(
                message_id=message.id)

            if message_receiver:

                message_receiver_serializer = MessageReceiversSerializer(
                    message_receiver, many=True
                )

                for receiver in message_receiver_serializer.data:
                    receiver_id = receiver["receiver_id"]
                    if not receiver_id:
                        return json_response(
                            success=False,
                            status_code=status.HTTP_404_NOT_FOUND,
                            message=SocialConst.RECEIVER_NOT_FOUND,
                            error=SocialConst.RECEIVER_NOT_FOUND,
                        )

                    try:
                        receiver_user = User.objects.get(id=receiver_id)
                    except User.DoesNotExist:
                        return json_response(
                            success=False,
                            status_code=status.HTTP_404_NOT_FOUND,
                            message=SocialConst.MEMBER_NOT_FOUND,
                            error=SocialConst.MEMBER_NOT_FOUND,
                        )

                    try:
                        member = FamilyMember.objects.get(
                            sender_id=user.id, receiver_mail=receiver_user.email
                        )
                    except FamilyMember.DoesNotExist:
                        return json_response(
                            success=False,
                            status_code=status.HTTP_404_NOT_FOUND,
                            message=SocialConst.RELATION_NOT_FOUND,
                            error=SocialConst.RELATION_NOT_FOUND,
                        )

                    receiver["profile_pic_url"] = receiver_user.profile_pic_url
                    receiver["fullname"] = receiver_user.fullname
                    receiver["relation"] = member.relation
                    receiver.pop("receiver_mail", None)

                message_data = message_serializer.data
                message_data["receivers"] = message_receiver_serializer.data

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.MESSAGE_FETCHED,
                    result=message_data,
                )

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MESSAGE_FETCHED,
                result=message_serializer.data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def patch(self, request, id):
        try:
            user = request.cur_user
            title = request.data.get("title")
            desc = request.data.get("desc")

            required_fields = {
                "title": title,
                "desc": desc,
            }
            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            try:
                message = Messages.objects.get(pk=id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.NO_MESSAGES,
                    error=SocialConst.NO_MESSAGES,
                )

            if message.sender_id.id != user.id:
                return json_response(success=False, status_code=status.HTTP_401_UNAUTHORIZED, message=SocialConst.CANNOT_EDIT_MESSAGE, error=SocialConst.CANNOT_EDIT_MESSAGE)

            message_data = {
                "title": title,
                "desc": desc,
            }
            message_serializer = MessageSerializer(
                message, data=message_data, partial=True)
            if message_serializer.is_valid():
                message_serializer.save()
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.MESSAGE_EDITED,
                    result=message_serializer.data,
                )
            else:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=message_serializer.errors,
                    error=message_serializer.errors,
                )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def delete(self, request, id):
        try:
            user = request.cur_user

            try:
                message = Messages.objects.get(pk=id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.MESSAGE_NOT_FOUND,
                    error=SocialConst.MESSAGE_NOT_FOUND,
                )

            if message.sender_id.id != user.id:
                return json_response(success=False, status_code=status.HTTP_401_UNAUTHORIZED, message=SocialConst.CANNOT_DELETE_MESSAGE, error=SocialConst.CANNOT_DELETE_MESSAGE)

            message.delete()

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MESSAGE_DELETED,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MessageForMeView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user = request.cur_user

            page_number = request.query_params.get('page', 1)
            page_size = int(request.query_params.get('page_size', 20))

            current_date_time = timezone.now()

            message_receivers = MessageReceivers.objects.filter(
                receiver_id=user.id)
            if not message_receivers.exists():

                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 0,
                }

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="You've got no messages",
                    result=result_data
                )

            message_ids = message_receivers.values_list(
                "message_id", flat=True)

            message = Messages.objects.filter(
                id__in=message_ids, scheduled_date_time__lte=current_date_time)

            if not message.exists():
                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 0,
                }

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="You've got no messages",
                    result=result_data
                )

            paginator = Paginator(message, page_size)
            page = paginator.get_page(page_number)

            message_serializer = MessageSerializer(page, many=True)

            for message in message_serializer.data:
                sender_id = message["sender_id"]

                try:
                    sender = User.objects.get(id=sender_id)
                except User.DoesNotExist:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_404_NOT_FOUND,
                        message="sender not found",
                        error=f"sender not found",
                    )

                # try:
                #     member = FamilyMember.objects.get(
                #         sender_id=user.id, receiver_mail=sender.email
                #     )
                # except FamilyMember.DoesNotExist:
                #     return json_response(
                #         success=False,
                #         status_code=status.HTTP_404_NOT_FOUND,
                #         message="relation not found",
                #         error=f"relation not found",
                #     )

                message["sender_fullname"] = sender.fullname
                message["sender_profile_pic_url"] = sender.profile_pic_url
                # message["relation"] = member.relation
                message.pop("on_date")

            result_data = {
                "rows": message_serializer.data,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="messages fetched",
                result=result_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MessageForMeByIdView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request, id):
        try:
            user = request.cur_user
            current_date_time = timezone.now()

            try:
                message = Messages.objects.get(
                    pk=id, scheduled_date_time__lte=current_date_time)
            except Messages.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Message not found or locked",
                    error="Message not found or locked"
                )

            try:
                message_receivers = MessageReceivers.objects.get(
                    message_id=id, receiver_id=user.id)
            except MessageReceivers.DoesNotExist:
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="You don't have access to this message",
                    error="You don't have access to this message"
                )

            message_serializer = MessageSerializer(message)

            sender_id = message_serializer.data.get("sender_id")
            try:
                sender = User.objects.get(id=sender_id)
            except User.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Sender not found",
                    error="Sender not found"
                )

            message_data = message_serializer.data
            message_data["sender_fullname"] = sender.fullname
            message_data["sender_profile_pic_url"] = sender.profile_pic_url
            message_data.pop("on_date", None)

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Message fetched successfully",
                result=message_data
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e)
            )

    # def get(self, request, id):
    #     try:
    #         user = request.cur_user

    #         current_date_time = timezone.now()

    #         try:
    #             message = Messages.objects.get(pk= id, scheduled_date_time__lte = current_date_time)
    #         except:
    #             return json_response(
    #                 success=False,
    #                 status_code=status.HTTP_404_NOT_FOUND,
    #                 message="message not found or locked",
    #                 error="message not found or locked",
    #             )

    #         try:
    #             message_receivers = MessageReceivers.objects.get(message_id=id, receiver_id=user.id)
    #         except:
    #             return json_response(
    #                 success= True,
    #                 status_code=status.HTTP_200_OK,
    #                 message="You dont have access of this message",
    #                 error="You dont have access of this message",
    #             )

    #         message_serializer = MessageSerializer(message)

    #         message = message_serializer.data
    #         sender_id = message["sender_id"]

    #         try:
    #             sender = User.objects.get(id=sender_id)
    #         except User.DoesNotExist:
    #             return json_response(
    #                 success=False,
    #                 status_code=status.HTTP_404_NOT_FOUND,
    #                 message="sender not found",
    #                 error=f"sender not found",
    #             )

    #         message["sender_fullname"] = sender.fullname
    #         message["sender_profile_pic_url"] = sender.profile_pic_url
    #         # message["relation"] = member.relation
    #         message.pop("on_date")

    #         # try:
    #         #     member = FamilyMember.objects.get(
    #         #         sender_id=user.id, receiver_mail=sender.email
    #         #     )
    #         # except FamilyMember.DoesNotExist:
    #         #     return json_response(
    #         #         success=False,
    #         #         status_code=status.HTTP_404_NOT_FOUND,
    #         #         message="relation not found",
    #         #         error=f"relation not found",
    #         #     )

    #         return json_response(
    #             success=True,
    #             status_code=status.HTTP_200_OK,
    #             message="messages fetched",
    #             result=message_serializer.data,
    #         )

    #     except Exception as e:
    #         return json_response(
    #             success=False,
    #             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #             message=ErrorConst.SOMETHING_WENT_WRONG,
    #             error=str(e),
    #         )


class MessageReceiverView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def post(self, request):
        try:
            user = request.cur_user
            message_id = request.data.get("message_id")
            receiver_id = request.data.get("receiver_id")

            required_fields = {"message_id": message_id,
                               "receiver_id": receiver_id}

            if validation_response := CheckValidations.check_missing_fields(
                required_fields=required_fields
            ):
                return validation_response

            try:
                receiver_message = Messages.objects.get(id=message_id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="message not found",
                    error="message not found",
                )

            try:
                message_receiver = MessageReceivers.objects.get(
                    message_id=message_id, receiver_id=receiver_id)
                if message_receiver:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message="Receiver alreday exist",
                        error="Receiver alreday exist",
                    )
            except:
                pass

            data = {"message_id": message_id, "receiver_id": receiver_id}

            message_receiver_serializer = MessageReceiversSerializer(data=data)
            if message_receiver_serializer.is_valid():
                message_receiver_serializer.save()
                return json_response(
                    success=True,
                    status_code=status.HTTP_201_CREATED,
                    message="Receiver added successfully",
                    result=message_receiver_serializer.data,
                )
            else:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=message_receiver_serializer.errors,
                    error=message_receiver_serializer.errors,
                )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MessageReceiverByIdView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def delete(self, request, id):
        try:
            user = request.cur_user
            try:
                message_receivers = MessageReceivers.objects.get(pk=id)
            except:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Receiver not found",
                    error="Receiver not found",
                )

            if user.id != message_receivers.message_id.sender_id.id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    message="not authorised to delete receiver",
                    error="not authorised to delete receiver",
                )

            message_receivers.delete()

            return json_response(
                success=True, status_code=status.HTTP_200_OK, message="Receiver removed successfully"
            )
        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class NotificationView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user = request.cur_user

            page_number = request.query_params.get('page', 1)
            page_size = int(request.query_params.get('page_size', 20))

            notifications = Notifications.objects.filter(user_id=user.id)
            if not notifications.exists():

                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 0,
                }

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="You've got no notifications",
                    result=result_data
                )

            paginator = Paginator(notifications, page_size)
            page = paginator.get_page(page_number)

            notification_serializer = NotificationSerializer(page, many=True)

            result_data = {
                "rows": notification_serializer.data,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Notifications fetched successfully",
                result=result_data
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

# apns2==0.7.2

# class push(APIView):
#     authentication_classes = [APIKeyAuthentication, TokenAuthentication]

#     def post(self, request):

#         device_token = 'YOUR_DEVICE_TOKEN'
#         message = "Hello, this is a test push notification"
#         send_ios_push_notification(device_token, message)


# from apns2.client import APNsClient
# from apns2.payload import Payload
# from apns2.credentials import TokenCredentials

# def send_ios_push_notification(device_token, message):
#     # Configuration
#     p12_certificate_path =os.getenv('P12_FILE_PATH')
#     p12_certificate_password =os.getenv('P12_PASSWORD')
#     # bundle_id = 'com.your.app.bundleid'
#     #     
#     # Initialize client
#     # For development (sandbox) environment:
#     client = APNsClient(
#         credentials=p12_certificate_path,
#         password=p12_certificate_password,
#         use_sandbox=True,
#         # use_alternative_port=False
#     )
    
#     # For production environment:
#     # client = APNsClient(
#     #     credentials=p12_certificate_path,
#     #     password=p12_certificate_password,
#     #     use_sandbox=False,
#     #     use_alternative_port=False
#     # )
    
#     # Create notification payload
#     payload = Payload(
#         alert=message,  # Main message
#         sound="default",            # Play default notification sound
#         badge=1,                    # App icon badge number
#         # custom={"key": "value"}     # Any custom data you want to send
#     )
    
#     # Send notification
#     try:
#         client.send_notification(
#             device_token,
#             payload,
#             # topic=bundle_id
#         )
#         print("Push notification sent successfully!")
#     except Exception as e:
#         print(f"Failed to send push notification: {str(e)}")
    


# from pushjack import APNsClient

# client = APNsClient('path/to/your/cert.pem', use_sandbox=True)

# # Send a simple push notification
# client.send('device_token', message="Hello World", badge=1)


