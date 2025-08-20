from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework import status
from utils.utilities import CheckValidations, json_response, format_date
from utils.constantsMessages import UserErrorConst, ErrorConst, SocialConst
from django.core.mail import send_mail
from middleware.authenticate import (
    APIKeyAuthentication,
    TokenAuthentication,
    IsUserAlive,
)
from .models import *
from .serializers import *
from django.db import transaction
from django.utils import timezone
from datetime import datetime
from django.core.paginator import Paginator, EmptyPage
from utils.utilities import run_notification
from subscription_app.models import Subscriptions
from users.models import Guardians
from dateutil import parser
from django.utils import timezone
from chat.models import ChatRoom

# from pushjack import APNSClient
# from pushjack import APNSMessage
# from pushjack import APNSClient, APNSMessage
from utils.template import send_invite_template
from django.db.models import Q
import boto3
from django.http import FileResponse, Http404
from django.conf import settings
import os
import tempfile
import ffmpeg
import threading

def threaded_thumbnail_and_update(message_id, video_url):
    thumbnail_url = thumbnail(video_url)
    if thumbnail_url:
        from .models import Messages
        Messages.objects.filter(id=message_id).update(thumbnail_url=thumbnail_url)




class InviteMemberView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def post(self, request):
        try:
            user = request.cur_user
            receiver_mail = request.data.get("receiver_mail")
            sender_relation = request.data.get("relation")
            if receiver_mail:
                receiver_mail = str(receiver_mail).strip().lower()
            required_fields = {
                "receiver_mail": receiver_mail,
                "sender_relation": sender_relation,
            }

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
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=SocialConst.CANT_INVITE_YOURSELF,
                    error=SocialConst.CANT_INVITE_YOURSELF,
                )

            receiver = User.objects.filter(email=receiver_mail).first()

            if receiver:
                # Check if an invitation already exists
                existing_invitations = FamilyMember.objects.filter(
                    Q(sender_id=user.id, receiver_mail=receiver_mail)
                    | Q(sender_id=receiver.id, receiver_mail=user.email)
                ).first()
                if existing_invitations is not None:
                    if existing_invitations.status == Status.ACCEPTED:
                        return json_response(
                            success=False,
                            status_code=status.HTTP_400_BAD_REQUEST,
                            message="relation already defined",
                            error="relation already defined",
                        )
                    elif existing_invitations.status == Status.PENDING:
                        if existing_invitations.sender_id.id == user.id:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_400_BAD_REQUEST,
                                message=SocialConst.INVITATION_ALREADY_SENT,
                                error=SocialConst.INVITATION_ALREADY_SENT,
                            )
                        else:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_400_BAD_REQUEST,
                                message="You are already invited by this user",
                                error="You are already invited by this user",
                            )
            else:
                # Check if an invitation already exists without a registered user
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
                notification_data = {
                    "user_id": member.id,
                    "sender_id": user.id,
                    "user_email": member.email,
                    "notification_type": NotificationType.INVITE,
                }
            except User.DoesNotExist:
                notification_data = {
                    # "user_id": member.id,
                    "user_email": receiver_mail,
                    "sender_id": user.id,
                    "notification_type": NotificationType.INVITE,
                }

            if receiver:
                notification_data |= {
                    "body": "Someone just sent you a family request, Please check your Notification inbox."
                }
                # body = "Someone just sent you a friend request, Please check your Notification inbox."
            else:
                # body = "You just received a friend request, Please check your email ."
                notification_data |= {
                    "body": "You just received a family request, Please check your email ."
                }
            # notification_data = {
            #     "user_id": member.id,
            #     "user_email": member.email,
            #     "notification_type": NotificationType.REQUEST,
            #     "body": body,
            # }
            notification_serializer = NotificationSerializer(data=notification_data)
            if notification_serializer.is_valid():
                notification_serializer.save()
            else:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message=notification_serializer.errors,
                    error=ErrorConst.MISSING_PARAMETER,
                )

            try:
                user_device = UserDevice.objects.filter(user_id=member.id)
                # .order_by('-updated_at').first()

                for device in user_device:
                    device_token = device.device_token
                    message = notification_data["body"]
                    run_notification(device_token, message)

            except:
                pass

            member_data = {
                "sender_id": user.id,
                "receiver_mail": receiver_mail,
                "sender_relation": sender_relation,
                "status": member_status,
            }

            member_serializer = FamilyMemberSerializer(data=member_data)
            if member_serializer.is_valid():
                member_serializer.save()
                # Send email invitation
                invite_link = f"https://apps.apple.com/in/app/alyfe/id6743434009"
                send_invite_template(
                    receiver_mail=receiver_mail,
                    name=user.fullname,
                    invite_link=invite_link,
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


class ReceivedMessagesView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            sender_id = request.query_params.get("sender_id")
            page_number = request.query_params.get("page", 1)
            page_size = int(request.query_params.get("page_size", 20))

            if not sender_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Sender ID is required",
                    error="Sender ID is required",
                )

            print("sender_id", sender_id)
            print("user_id", user.id)

            # received messages
            # received_messages = Messages.objects.filter(
            #     Q(
            #         sender_id=sender_id,
            #         id__in=MessageReceivers.objects.filter(
            #             receiver_id=user.id
            #         ).values_list("message_id", flat=True),
            #     ),
            #     scheduled_date_time__lte=timezone.now(),
            # ).order_by("-created_at")

            received_messages = (
                Messages.objects.filter(
                    Q(
                        sender_id=sender_id,
                        id__in=MessageReceivers.objects.filter(
                            receiver_id=user.id
                        ).values_list("message_id", flat=True),
                    ),
                    scheduled_date_time__lte=timezone.now(),
                )
                .filter(
                    Q(upon_passing=False)
                    | (Q(upon_passing=True) & (Q(sender_id__is_alive=False)))
                )
                .order_by("-created_at")
            )
            print("received messages", received_messages)
            if not received_messages.exists():
                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 0,
                }
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="No messages found",
                    result=result_data,
                )

            paginator = Paginator(received_messages, page_size)
            page = paginator.get_page(page_number)

            message_serializer = MessageSerializer(page, many=True)

            response_data = []
            for message in message_serializer.data:
                sender = User.objects.filter(id=message["sender_id"]).first()
                if sender:
                    response_data.append(
                        {
                            "id": message["id"],
                            "sender_id": message["sender_id"],
                            "sender_fullname": sender.fullname,
                            "sender_profile_pic_url": sender.profile_pic_url,
                            "title": message["title"],
                            "desc": message["desc"],
                            "event_type": message["event_type"],
                            "media_url": message["media_url"],
                            "message_type": message["message_type"],
                            "music_track": message["music_track"],
                            "scheduled_date_time": message["scheduled_date_time"],
                            "is_downloadable": message["is_downloadable"],
                            "created_at": message["created_at"],
                            "thumbnail_url": message["thumbnail_url"],
                            "receivers": [],
                        }
                    )

            result_data = {
                "rows": response_data,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Messages fetched successfully",
                result=result_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class SentMessagesView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            sender_id = request.query_params.get("sender_id")
            page_number = request.query_params.get("page", 1)
            page_size = int(request.query_params.get("page_size", 20))

            if not sender_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Receiver ID is required",
                    error="Receiver ID is required",
                )

            # Get sent messages
            sent_messages = Messages.objects.filter(
                Q(
                    sender_id=user.id,
                    id__in=MessageReceivers.objects.filter(
                        receiver_id=sender_id
                    ).values_list("message_id", flat=True),
                )
            ).order_by("-created_at")

            if not sent_messages.exists():
                result_data = {
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 1,
                }
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="No messages found",
                    result=result_data,
                )

            # Apply pagination
            paginator = Paginator(sent_messages, page_size)
            try:
                current_page = paginator.page(page_number)
            except EmptyPage:
                current_page = paginator.page(paginator.num_pages)

            response_data = {
                "rows": [],
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": current_page.number,
            }

            # Process messages
            for message in current_page:
                receivers = MessageReceivers.objects.filter(message_id=message.id)
                receivers_data = []

                if receivers.exists():
                    for receiver in receivers:
                        try:
                            receiver_user = User.objects.get(id=receiver.receiver_id.id)
                            family_relation = FamilyMember.objects.filter(
                                Q(
                                    sender_id=message.sender_id.id,
                                    receiver_id=receiver_user.id,
                                )
                                | Q(
                                    receiver_id=message.sender_id.id,
                                    sender_id=receiver_user.id,
                                )
                            ).first()

                            receivers_data.append(
                                {
                                    "id": str(receiver.id),
                                    "fullname": receiver_user.fullname,
                                    "profile_pic_url": receiver_user.profile_pic_url,
                                    "receiver_id": str(receiver_user.id),
                                    "relation": (
                                        family_relation.receiver_relation
                                        if family_relation
                                        else None
                                    ),
                                    "created_at": (
                                        receiver.created_at.isoformat()
                                        if receiver.created_at
                                        else None
                                    ),
                                    "message_id": str(message.id),
                                }
                            )
                        except User.DoesNotExist:
                            continue

                response_data["rows"].append(
                    {
                        "id": str(message.id),
                        "created_at": (
                            message.created_at.isoformat()
                            if message.created_at
                            else None
                        ),
                        "title": message.title,
                        "desc": message.desc,
                        "event_type": message.event_type,
                        "media_url": message.media_url
                        or [{"extension": "", "media_url": ""}],
                        "message_type": message.message_type,
                        "music_track": message.music_track,
                        "scheduled_date_time": (
                            message.scheduled_date_time.isoformat()
                            if message.scheduled_date_time
                            else None
                        ),
                        "is_downloadable": message.is_downloadable,
                        "receivers": receivers_data,
                        "thumbnail_url": message.thumbnail_url,
                        "sender_id": str(message.sender_id.id),
                        "sender_fullname": message.sender_id.fullname,
                        "sender_profile_pic_url": message.sender_id.profile_pic_url,
                    }
                )

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Messages fetched successfully",
                result=response_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MemberInviteActionView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def post(
        self,
        request,
    ):
        try:
            user = request.cur_user
            action = request.data.get("action")  # 'accept' or 'reject'
            member_id = request.data.get("member_id")
            notification_id = request.data.get("notification_id")
            receiver_relation = request.data.get("receiver_relation")
            if action not in ["accept", "reject"]:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Invalid action",
                    error="Action must be either 'accept' or 'reject'",
                )
            if not notification_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="notification_id is required",
                    error="notification_id is required",
                )

            try:
                invite = FamilyMember.objects.get(
                    id=member_id,
                    receiver_mail=user.email,
                )
                if invite.status != "pending":
                    return json_response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message="no pending invite found",
                        error="no pending invite found",
                    )
            except FamilyMember.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Invite not Found",
                    error="Invite not Found",
                )

            invite.status = "accepted" if action == "accept" else "rejected"
            invite.receiver_id = user
            invite.receiver_relation = receiver_relation
            invite.save()

            if action == "accept":
                if not receiver_relation:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message="receiver_relation is required",
                        error="receiver_relation is required",
                    )
                # Send notification to sender
                body = f"{user.fullname} has accepted your friend request"
                notification_data = {
                    "user_id": invite.sender_id.id,
                    "notification_type": NotificationType.INFORMATION,
                    "body": body,
                }
                notification_serializer = NotificationSerializer(data=notification_data)
                if notification_serializer.is_valid():
                    notification_serializer.save()
                else:
                    return json_response(
                        success=False,
                        status_code=status.HTTP_400_BAD_REQUEST,
                        message=notification_serializer.errors,
                        error=ErrorConst.MISSING_PARAMETER,
                    )
                try:
                    user_device = UserDevice.objects.filter(user_id=invite.sender_id.id)
                    # .order_by('-updated_at').first()

                    for device in user_device:
                        device_token = device.device_token
                        message = body
                        run_notification(device_token, message)

                except:
                    pass
            elif action == "reject":
                # # Send notification to sender
                # body = f"{user.fullname} has rejected your friend request"
                # notification_data = {
                #     "user_id": invite.sender_id.id,
                #     "notification_type": NotificationType.REQUEST,
                #     "body": body,
                # }
                # notification_serializer = NotificationSerializer(data=notification_data)
                # if notification_serializer.is_valid():
                #     notification_serializer.save()
                # try:
                #     user_device = UserDevice.objects.filter(user_id=user.id)
                #     # .order_by('-updated_at').first()

                #     for device in user_device:
                #         device_token = device.device_token
                #         message = body
                #         run_notification(device_token, message)

                # except:
                #     pass

                # delete request
                invite.delete()

            notification = Notifications.objects.filter(
                id=notification_id,
            )
            notification.delete()

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=f"Invitation {action}ed successfully",
                result=FamilyMemberSerializer(invite).data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


# class FetchFamilyMemberRequestView(APIView):
#     authentication_classes = [APIKeyAuthentication, TokenAuthentication]

#     def get(self, request):
#         try:
#             user = request.cur_user
#             members = FamilyMember.objects.filter(receiver_mail=user.email, status='pending')
#             if not members.exists():
#                 return json_response(
#                     success=True,
#                     status_code=status.HTTP_200_OK,
#                     message="No pending requests found",
#                     result=[]
#                 )
#             response = [
#                 {
#                     "sender_id": member.sender_id,
#                     "sender_custom_relation": member.sender_custom_relation,
#                     "sender_relation": member.sender_relation,
#                     "status": member.status,
#                 }
#                 for member in members
#             ]
#             return json_response(
#                 success=True,
#                 status_code=status.HTTP_200_OK,
#                 message=SocialConst.FAMILY_MEMBERS_FOUND,
#                 result=response
#             )
#         except Exception as e:
#             return json_response(
#                 success=False,
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 message=ErrorConst.SOMETHING_WENT_WRONG,
#                 error=str(e)
#             )


class fetchInvitersView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            sender_id = request.query_params.get("sender_id")

            if not sender_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Sender ID is required",
                    error="Sender ID is required",
                )
            try:
                sender = User.objects.get(id=sender_id)
            except User.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Sender not found",
                    error="Sender not found",
                )

            members = FamilyMember.objects.filter(
                sender_id=sender_id, receiver_mail=user.email, status="pending"
            ).first()

            if not members:
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="No pending requests found",
                    result=[],
                )

            response = {
                "member_id": members.id,
                "sender_profile_image": sender.profile_pic_url,
                "sender_fullname": sender.fullname,
                "sender_email": sender.email,
                "sender_relation": members.sender_relation,
                "status": members.status,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.FAMILY_MEMBERS_FOUND,
                result=response,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class FamilyMemberDetailView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            sender_id = request.query_params.get("sender_id")

            if not sender_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Sender ID is required",
                    error="Sender ID is required",
                )

            try:
                inviter = User.objects.get(id=sender_id)
            except User.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Sender not found",
                    error="Sender not found",
                )
            print("sender_id", sender_id)
            print("user_id", user.id)
            #  curr User is receiver
            family_member = FamilyMember.objects.filter(
                Q(sender_id=sender_id, receiver_mail=user.email)
                | Q(sender_id=user.id, receiver_mail=inviter.email),
                status="accepted",
            ).first()

            print(family_member)

            # Get shared messages through MessageReceivers
            sent_messages = Messages.objects.filter(
                Q(
                    sender_id=user.id,
                    id__in=MessageReceivers.objects.filter(
                        receiver_id=sender_id
                    ).values_list("message_id", flat=True),
                )
            ).order_by("-created_at")

            # received messsages
            received_messages = Messages.objects.filter(
                Q(
                    sender_id=sender_id,
                    id__in=MessageReceivers.objects.filter(
                        receiver_id=user.id
                    ).values_list("message_id", flat=True),
                ),
                scheduled_date_time__lte=timezone.now(),
            ).order_by("-created_at")

            guardian = False
            is_guardian = False
            try:
                Guardians.objects.get(user_id=user.id, guardian_id=sender_id)
                guardian = True

            except Guardians.DoesNotExist:
                pass

            try:
                Guardians.objects.get(user_id=sender_id, guardian_id=user.id)
                is_guardian = True

            except Guardians.DoesNotExist:
                pass

            response_data = {
                "relation": (
                    family_member.sender_relation
                    if user.id == family_member.sender_id.id
                    else family_member.receiver_relation
                ),
                "inviter_fullname": inviter.fullname,
                "inviter_profile_image": inviter.profile_pic_url,
                "inviter_id": inviter.id,
                "is_alive": inviter.is_alive,
                # "sent_messages": (
                #     MessageSerializer(sent_messages, many=True).data
                #     if sent_messages
                #     else []
                # ),
                # "received_messages": (
                #     MessageSerializer(received_messages, many=True).data
                #     if received_messages
                #     else []
                # ),
                "guardian": guardian,
                "is_guardian": is_guardian,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Family member details fetched successfully",
                result=response_data,
            )

        except FamilyMember.DoesNotExist:
            return json_response(
                success=False,
                status_code=status.HTTP_404_NOT_FOUND,
                message="Family member not found",
                error="No such family connection exists",
            )
        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class UpdateRelationView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def patch(self, request):
        try:
            user = request.cur_user
            data = request.data
            member_id = data.get("member_id")
            relation = data.get("relation")

            if not relation:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Relation is required",
                    error="Relation is required",
                )
            if not member_id:
                return json_response(
                    success=False,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="Member ID is required",
                    error="Member ID is required",
                )
            try:
                family_member = FamilyMember.objects.get(id=member_id)
            except FamilyMember.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Family member not found",
                    error="No such family connection exists",
                )

            # If the current user is the receiver
            if family_member.receiver_id.id == user.id:
                family_member.receiver_relation = relation
                # print("family_member.receiver_relation", family_member.receiver_relation)
            # If the current user is the sender
            if family_member.sender_id.id == user.id:
                family_member.sender_relation = relation
                # print("family_member.sender_relation", family_member.sender_relation)

            family_member.save()

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Family member updated successfully",
                result=FamilyMemberSerializer(family_member).data,
            )
        except FamilyMember.DoesNotExist:
            return json_response(
                success=False,
                status_code=status.HTTP_404_NOT_FOUND,
                message="Family member not found",
                error="No such family connection exists",
            )
        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MemberView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user

            # Fetch members where the user is the sender
            sent_members_queryset = FamilyMember.objects.filter(sender_id=user.id)
            print("sender", sent_members_queryset)

            # Fetch members where the user is the receiver
            received_members_queryset = FamilyMember.objects.filter(
                receiver_mail=user.email
            )
            print("receiver", received_members_queryset)

            # Combine both querysets
            combined_queryset = sent_members_queryset | received_members_queryset
            print(combined_queryset)
            if not combined_queryset.exists():
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                    result=[],
                )

            # Serialize the combined queryset
            member_serializer = FamilyMemberSerializer(combined_queryset, many=True)
            member_data = member_serializer.data
            print(member_data)

            # Fetch user details for the sender and receiver emails
            sender_ids = [
                member["sender_id"] for member in member_data if member["sender_id"]
            ]
            senders = User.objects.filter(
                id__in=sender_ids, status="active", deleted_at=None
            )
            sender_dict = {sender.id: sender for sender in senders}

            enriched_member_data = []

            for member in member_data:
                sender_id = member.get("sender_id")
                receiver_mail = member.get("receiver_mail")
                member_obj = {}

                # If the current user is the receiver
                if receiver_mail == user.email:
                    sender = sender_dict.get(sender_id)

                    guardian = False
                    is_guardian = False
                    try:
                        Guardians.objects.get(user_id=user.id, guardian_id=sender_id)
                        guardian = True

                    except Guardians.DoesNotExist:
                        pass
                    try:
                        Guardians.objects.get(user_id=sender_id, guardian_id=user.id)
                        is_guardian = True
                    except Guardians.DoesNotExist:
                        pass

                    if sender:
                        member_obj["id"] = member["id"]
                        member_obj["relation"] = (
                            member["receiver_relation"]
                            if member["receiver_relation"]
                            else ""
                        )
                        member_obj["profile_pic_url"] = sender.profile_pic_url
                        member_obj["fullname"] = sender.fullname
                        member_obj["user_id"] = sender.id
                        member_obj["status"] = member["status"]
                        member_obj["receiver_id"] = sender.id
                        member_obj["custom_relation"] = (
                            member["receiver_relation"]
                            if member["receiver_relation"]
                            else None
                        )
                        member_obj["guardian"] = guardian
                        member_obj["is_guardian"] = is_guardian

                        # member.pop("sender_id", None)

                # case receiverId = "receiver_id"

                # If the current user is the sender
                if sender_id == user.id:
                    receiver = User.objects.filter(email=receiver_mail).first()
                    if receiver:
                        guardian = False
                        is_guardian = False
                        try:
                            Guardians.objects.get(
                                user_id=user.id, guardian_id=receiver.id
                            )
                            guardian = True

                        except Guardians.DoesNotExist:
                            pass
                        try:
                            Guardians.objects.get(
                                user_id=receiver.id, guardian_id=user.id
                            )
                            is_guardian = True
                        except Guardians.DoesNotExist:
                            pass
                        member_obj["id"] = member["id"]
                        member_obj["fullname"] = receiver.fullname
                        member_obj["profile_pic_url"] = receiver.profile_pic_url
                        member_obj["relation"] = member["sender_relation"]
                        member_obj["user_id"] = receiver.id
                        member_obj["status"] = member["status"]
                        member_obj["receiver_id"] = receiver.id if receiver else None
                        member_obj["custom_relation"] = (
                            member["sender_relation"]
                            if member["sender_relation"]
                            else None
                        )
                        member_obj["guardian"] = guardian
                        member_obj["is_guardian"] = is_guardian

                        # member.pop("receiver_mail", None)

                if member_obj:
                    enriched_member_data.append(member_obj)

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MEMBERS_FETCHED,
                result=enriched_member_data,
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
    permission_classes = [IsUserAlive]

    def delete(self, request, id):
        try:
            user = request.cur_user

            try:
                member = FamilyMember.objects.get(pk=id)
            except FamilyMember.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                    error=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                )

            # Determine the receiver's ID based on the member's sender/receiver relationship
            if member.sender_id.id == user.id:
                receiver_email = member.receiver_mail
                try:
                    receiver = User.objects.get(email=receiver_email)
                    receiver_id = receiver.id
                    try:
                        Guardians.objects.get(
                            user_id=user.id, guardian_id=receiver_id
                        ).delete()
                    except Guardians.DoesNotExist:
                        pass
                    try:
                        Guardians.objects.get(
                            guardian_id=user.id, user_id=receiver_id
                        ).delete()
                    except Guardians.DoesNotExist:
                        pass

                    try:
                        ChatRoom.objects.filter(participants=user.id).filter(participants=receiver_id).delete()
                    except ChatRoom.DoesNotExist:
                        pass

                except User.DoesNotExist:
                    receiver_id = None
            else:
                receiver_id = member.sender_id.id

            # Delete the family member record
            member.delete()

            # Delete associated message receivers if applicable
            if receiver_id:
                message_receivers = MessageReceivers.objects.filter(
                    message_id__sender_id=user.id, receiver_id=receiver_id
                )

                if message_receivers.exists():
                    message_receivers.delete()

                massage_receiver = MessageReceivers.objects.filter(
                    message_id__sender_id=receiver_id, receiver_id=user.id
                )

                if massage_receiver.exists():
                    massage_receiver.delete()
                try:
                    Guardians.objects.get(
                        user_id=user.id, guardian_id=receiver_id
                    ).delete()
                except Guardians.DoesNotExist:
                    pass
                try:
                    Guardians.objects.get(
                        guardian_id=user.id, user_id=receiver_id
                    ).delete()
                except Guardians.DoesNotExist:
                    pass

                try:
                    ChatRoom.objects.filter(participants=user.id).filter(participants=receiver_id).delete()
                except ChatRoom.DoesNotExist:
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


def delete_from_member(email):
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
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            page_number = request.query_params.get("page", 1)
            page_size = int(request.query_params.get("page_size", 20))

            message = Messages.objects.filter(sender_id=user.id)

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
                    result=result_data,
                )

            paginator = Paginator(message, page_size)
            page = paginator.get_page(page_number)
            message_serializer = MessageSerializer(page, many=True)

            response_data = []
            for item in message_serializer.data:
                message_receivers = MessageReceivers.objects.filter(
                    message_id=item["id"]
                )
                receivers_data = []

                if message_receivers:
                    for receiver in message_receivers:
                        try:
                            receiver_user = User.objects.get(id=receiver.receiver_id.id)
                            family_relation = FamilyMember.objects.filter(
                                Q(sender_id=user.id, receiver_mail=receiver_user.email)
                                | Q(
                                    sender_id=receiver_user.id, receiver_mail=user.email
                                )
                            ).first()

                            receivers_data.append(
                                {
                                    "id": str(receiver.id),
                                    "fullname": receiver_user.fullname,
                                    "profile_pic_url": receiver_user.profile_pic_url,
                                    "receiver_id": str(receiver_user.id),
                                    "relation": (
                                        family_relation.receiver_relation
                                        if family_relation
                                        else None
                                    ),
                                    "created_at": (
                                        receiver.created_at.isoformat()
                                        if receiver.created_at
                                        else None
                                    ),
                                    "message_id": str(item["id"]),
                                }
                            )
                        except User.DoesNotExist:
                            continue

                sender = User.objects.get(id=item["sender_id"])
                formatted_message = {
                    "id": str(item["id"]),
                    "created_at": item["created_at"],
                    "title": item["title"],
                    "desc": item["desc"],
                    "event_type": item["event_type"],
                    "media_url": item["media_url"]
                    or [{"extension": "", "media_url": ""}],
                    "message_type": item["message_type"],
                    "music_track": item["music_track"],
                    "scheduled_date_time": item["scheduled_date_time"],
                    "is_downloadable": item["is_downloadable"],
                    "receivers": receivers_data,
                    "sender_id": str(sender.id),
                    "sender_fullname": sender.fullname,
                    "sender_profile_pic_url": sender.profile_pic_url,
                    "thumbnail_url": item["thumbnail_url"],
                }
                response_data.append(formatted_message)

            result_data = {
                "rows": response_data,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Messages fetched successfully",
                result=result_data,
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
                message_type = request.data.get("message_type", MESSAGE_TYPE.POST)
                is_downloadable = request.data.get("is_downloadable", False)
                music_track = request.data.get("music_track", None)
                scheduled_date_time = request.data.get(
                    "scheduled_date_time", str(timezone.now())
                )
                on_date = request.data.get("on_date")
                upon_passing = request.data.get("upon_passing", False)
                message_receivers = request.data.get("message_receivers", None)

                print("scheduled_date_time", scheduled_date_time)

                if not scheduled_date_time:
                    scheduled_date_time = str(timezone.now())
                subscription = (
                    Subscriptions.objects.exclude(status="pending")
                    .filter(user_id=user.id)
                    .first()
                )
                messages_count = Messages.objects.filter(sender_id=user.id).count()
                if messages_count >= 15 and (
                    (subscription is not None and subscription.status != "active")
                    or subscription is None
                ):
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
                notification_sent = False
                # 2025-05-26T08:26:00Z
                scheduled_dt = parser.parse(scheduled_date_time)
                thumbnail_url = None
                if scheduled_dt <= timezone.now():
                    notification_sent = True
                # if message_type == MESSAGE_TYPE.POST and media_url and len(media_url) > 0:
                #     video_url = next(
                #         (item for item in media_url if item["extension"] == "mov"), None
                #     )
                #     print("video_url", video_url)
                #     thumbnail_url = thumbnail(video_url.get("media_url"))
                #     print("thumbnail_url", thumbnail_url)

                message_data = {
                    "sender_id": user.id,
                    "title": title,
                    "desc": desc,
                    "event_type": event_type,
                    "media_url": media_url,
                    "scheduled_date_time": scheduled_date_time,
                    "upon_passing": upon_passing,
                    "message_type": message_type,
                    "music_track": music_track,
                    "is_downloadable": is_downloadable,
                    "notification_sent": notification_sent,
                    "thumbnail_url": thumbnail_url if thumbnail_url else None,
                }

                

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
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=SocialConst.RECEIVER_NOT_FOUND,
                                error=SocialConst.RECEIVER_NOT_FOUND,
                            )

                        try:
                            member = FamilyMember.objects.filter(
                                Q(sender_id=user.id, receiver_mail=receiver_user.email)
                                | Q(
                                    sender_id=receiver_user.id, receiver_mail=user.email
                                )
                            )
                        except:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=f"Receiver {receiver_user.fullname} is not a family member",
                                error=f"Receiver {receiver_user.fullname} is not a family member",
                            )

                message_serializer = MessageSerializer(data=message_data)
                if message_serializer.is_valid():
                    message_serializer.save()

                    message_id = message_serializer.data.get("id")
                    if message_type == MESSAGE_TYPE.POST:
                        if media_url and len(media_url) > 0:
                            video_item = next((item for item in media_url if item["extension"] == "mov"), None)
                            if video_item:
                                threading.Thread(
                                    target=threaded_thumbnail_and_update,
                                    args=(message_id, video_item.get("media_url"))
                                ).start()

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

                                receiver_user = User.objects.get(id=receiver_id)

                                body = f"Hey, {user.fullname} has sent you a new message. This will be unlocked on {formatted_date}"
                                if scheduled_dt <= timezone.now():
                                    body = f"Hey, {user.fullname} has sent you a new message."
                                notification_data = {
                                    "user_id": receiver_user.id,
                                    "notification_type": NotificationType.NEW_MESSAGE,
                                    "body": body,
                                }
                                notification_serializer = NotificationSerializer(
                                    data=notification_data
                                )
                                if notification_serializer.is_valid():

                                    notification_serializer.save()
                                try:
                                    # user_device = UserDevice.objects.filter(user_id = receiver_user.id).first()
                                    # device_token = user_device.device_token
                                    # message = body
                                    # run_notification(device_token, message)

                                    user_device = UserDevice.objects.filter(
                                        user_id=receiver_user.id
                                    )
                                    # .order_by('-updated_at').first()

                                    for device in user_device:
                                        device_token = device.device_token
                                        message = body
                                        threading.Thread(
                                            target=run_notification,
                                            args=(device_token, message)
                                        ).start()
                                except:
                                    pass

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
    permission_classes = [IsUserAlive]

    def get(self, request, id):
        try:
            user = request.cur_user
            try:
                message = Messages.objects.get(pk=id)
            except Messages.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message=SocialConst.NO_MESSAGES,
                    error=SocialConst.NO_MESSAGES,
                )

            message_serializer = MessageSerializer(message)
            message_data = message_serializer.data

            # Get message receivers
            receivers = MessageReceivers.objects.filter(message_id=message.id)
            receivers_data = []

            if message.sender_id.id == user.id:
                # Current user is sender
                if receivers.exists():
                    for receiver in receivers:
                        try:
                            receiver_user = User.objects.get(id=receiver.receiver_id.id)
                            family_relation = FamilyMember.objects.filter(
                                Q(
                                    sender_id=message.sender_id.id,
                                    receiver_id=receiver_user.id,
                                )
                                | Q(
                                    receiver_id=message.sender_id.id,
                                    sender_id=receiver_user.id,
                                )
                            ).first()

                            receivers_data.append(
                                {
                                    "id": str(receiver.id),
                                    "fullname": receiver_user.fullname,
                                    "profile_pic_url": receiver_user.profile_pic_url,
                                    "receiver_id": str(receiver_user.id),
                                    "relation": (
                                        family_relation.receiver_relation
                                        if family_relation
                                        else None
                                    ),
                                    "created_at": (
                                        receiver.created_at.isoformat()
                                        if receiver.created_at
                                        else None
                                    ),
                                    "message_id": str(message.id),
                                }
                            )
                        except User.DoesNotExist:
                            continue

                response_data = {
                    "id": str(message.id),
                    "created_at": (
                        message.created_at.isoformat() if message.created_at else None
                    ),
                    "title": message.title,
                    "desc": message.desc,
                    "event_type": message.event_type,
                    "media_url": message.media_url
                    or [{"extension": "", "media_url": ""}],
                    "message_type": message.message_type,
                    "music_track": message.music_track,
                    "scheduled_date_time": (
                        message.scheduled_date_time.isoformat()
                        if message.scheduled_date_time
                        else None
                    ),
                    "is_downloadable": message.is_downloadable,
                    "receivers": receivers_data,
                    "sender_id": str(message.sender_id.id),
                    "sender_fullname": message.sender_id.fullname,
                    "sender_profile_pic_url": message.sender_id.profile_pic_url,
                    "thumbnail_url": message.thumbnail_url,
                }
            else:
                # Current user is receiver
                response_data = {
                    "id": str(message.id),
                    "created_at": (
                        message.created_at.isoformat() if message.created_at else None
                    ),
                    "title": message.title,
                    "desc": message.desc,
                    "event_type": message.event_type,
                    "media_url": message.media_url
                    or [{"extension": "", "media_url": ""}],
                    "message_type": message.message_type,
                    "music_track": message.music_track,
                    "scheduled_date_time": (
                        message.scheduled_date_time.isoformat()
                        if message.scheduled_date_time
                        else None
                    ),
                    "is_downloadable": message.is_downloadable,
                    "receivers": [],
                    "sender_id": str(message.sender_id.id),
                    "sender_fullname": message.sender_id.fullname,
                    "sender_profile_pic_url": message.sender_id.profile_pic_url,
                    "thumbnail_url": message.thumbnail_url,
                }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message=SocialConst.MESSAGE_FETCHED,
                result=response_data,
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
                return json_response(
                    success=False,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    message=SocialConst.CANNOT_EDIT_MESSAGE,
                    error=SocialConst.CANNOT_EDIT_MESSAGE,
                )

            message_data = {
                "title": title,
                "desc": desc,
            }
            message_serializer = MessageSerializer(
                message, data=message_data, partial=True
            )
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
                return json_response(
                    success=False,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    message=SocialConst.CANNOT_DELETE_MESSAGE,
                    error=SocialConst.CANNOT_DELETE_MESSAGE,
                )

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
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user

            page_number = request.query_params.get("page", 1)
            page_size = int(request.query_params.get("page_size", 20))

            current_date_time = timezone.now()

            message_receivers = MessageReceivers.objects.filter(receiver_id=user.id)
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
                    result=result_data,
                )

            message_ids = message_receivers.values_list("message_id", flat=True)

            message = (
                Messages.objects.filter(
                    id__in=message_ids, scheduled_date_time__lte=current_date_time
                )
                .filter(
                    Q(upon_passing=False)
                    | (Q(upon_passing=True) & (Q(sender_id__is_alive=False)))
                )
                .order_by("-created_at")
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
                    message="You've got no messages",
                    result=result_data,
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
                message["receivers"] = []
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
    permission_classes = [IsUserAlive]

    def get(self, request, id):
        try:
            user = request.cur_user
            current_date_time = timezone.now()

            try:
                message = Messages.objects.get(
                    pk=id, scheduled_date_time__lte=current_date_time
                )
            except Messages.DoesNotExist:
                return json_response(
                    success=False,
                    status_code=status.HTTP_404_NOT_FOUND,
                    message="Message not found or locked",
                    error="Message not found or locked",
                )

            try:
                message_receivers = MessageReceivers.objects.get(
                    message_id=id, receiver_id=user.id
                )
            except MessageReceivers.DoesNotExist:
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="You don't have access to this message",
                    error="You don't have access to this message",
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
                    error="Sender not found",
                )

            message_data = message_serializer.data
            message_data["sender_fullname"] = sender.fullname
            message_data["sender_profile_pic_url"] = sender.profile_pic_url
            message_data["receivers"] = []
            message_data.pop("on_date", None)
            print("message_data", message_data)
            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Message fetched successfully",
                result=message_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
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
    permission_classes = [IsUserAlive]

    def post(self, request):
        try:
            user = request.cur_user
            message_id = request.data.get("message_id")
            receiver_id = request.data.get("receiver_id")

            required_fields = {"message_id": message_id, "receiver_id": receiver_id}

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
                    message_id=message_id, receiver_id=receiver_id
                )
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

            # notification
            formatted_date = format_date(str(receiver_message.scheduled_date_time))

            body = f"Hey, {user.fullname} has sent you a new message. This will be unlocked on {formatted_date}"

            notification_data = {
                "user_id": receiver_id,
                "notification_type": NotificationType.NEW_MESSAGE,
                "body": body,
            }
            notification_serializer = NotificationSerializer(data=notification_data)
            if notification_serializer.is_valid():
                notification_serializer.save()

            try:
                # user_device = UserDevice.objects.filter(user_id = receiver_user.id).first()
                # device_token = user_device.device_token
                # message = body
                # run_notification(device_token, message)

                user_device = UserDevice.objects.filter(user_id=receiver_id)
                # .order_by('-updated_at').first()

                for device in user_device:
                    device_token = device.device_token
                    message = body
                    run_notification(device_token, message)
            except:
                pass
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
    permission_classes = [IsUserAlive]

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
                success=True,
                status_code=status.HTTP_200_OK,
                message="Receiver removed successfully",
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
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            print(user)

            page_number = request.query_params.get("page", 1)
            page_size = int(request.query_params.get("page_size", 20))

            notifications = Notifications.objects.filter(
                Q(user_id=user.id) | Q(user_email=user.email)
            ).order_by("-created_at")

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
                    result=result_data,
                )
            # Update user_id for notifications that have matching email but no user_id
            notifications.filter(user_id__isnull=True, user_email=user.email).update(
                user_id=user.id
            )
            notifications.filter(is_read=False).update(is_read=True)

            paginator = Paginator(notifications, page_size)
            page = paginator.get_page(page_number)

            notification_response = [
                {
                    "id": str(notification.id),  # Convert UUID to string
                    "user_id": (
                        str(notification.user_id.id) if notification.user_id else None
                    ),
                    "notification_type": notification.notification_type,
                    "body": notification.body,
                    "created_at": (
                        notification.created_at.isoformat()
                        if notification.created_at
                        else None
                    ),
                    "updated_at": (
                        notification.updated_at.isoformat()
                        if notification.updated_at
                        else None
                    ),
                    "is_read": notification.is_read,
                    "sender_id": (
                        str(notification.sender_id.id) if notification.sender_id else ""
                    ),  # Convert Sender ID to string
                    "user_email": notification.user_email or "",
                }
                for notification in page
            ]

            result_data = {
                "rows": notification_response,
                "total_pages": paginator.num_pages,
                "total_items": paginator.count,
                "current_page": page.number,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Notifications fetched successfully",
                result=result_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class NotificationBatchView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            print(user)

            notifications = Notifications.objects.filter(
                Q(user_id=user.id) | Q(user_email=user.email)
            ).order_by("-created_at")

            if not notifications.exists():

                result_data = {"unread_count": 0}

                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message="Notifications count",
                    result=result_data,
                )

            unread_notification = notifications.filter(is_read=False).count()

            result_data = {
                "unread_count": unread_notification,
            }

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Notifications count",
                result=result_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class AllMessagesView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        # try:
        page_number = request.query_params.get("page", 1)
        page_size = int(request.query_params.get("page_size", 20))
        user = request.cur_user
        current_time = timezone.now()
        # Get all messages where user is either sender or receiver
        messages_sent = Messages.objects.filter(sender_id=user.id).order_by(
            "-created_at"
        )
        messages_received = (
            Messages.objects.filter(
                id__in=MessageReceivers.objects.filter(receiver_id=user.id).values_list(
                    "message_id", flat=True
                ),
                scheduled_date_time__lte=current_time,
            )
            .filter(
                Q(upon_passing=False) | Q(upon_passing=True, sender_id__is_alive=False)
            )
            .order_by("-created_at")
        )

        messages = messages_sent | messages_received
        messages = messages.order_by("-created_at")

        if not messages.exists():
            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="You've got no messages",
                result={
                    "rows": [],
                    "total_pages": 0,
                    "total_items": 0,
                    "current_page": 1,
                },
            )

        # Apply pagination
        paginator = Paginator(messages, page_size)
        try:
            current_page = paginator.page(page_number)
        except EmptyPage:
            # If page is out of range, deliver last page of results
            current_page = paginator.page(paginator.num_pages)

        response_data = {
            "rows": [],
            "total_pages": paginator.num_pages,
            "total_items": paginator.count,
            "current_page": current_page.number,
        }

        # Process only the messages on the current page
        for message in current_page:
            # Get message receivers
            receivers = MessageReceivers.objects.filter(message_id=message.id)
            # print(message.sender_id.id, user.id)
            if message.sender_id.id == user.id:
                # Current user is sender
                receivers = MessageReceivers.objects.filter(message_id=message.id)
                receivers_data = []
                if receivers.exists():
                    for receiver in receivers:
                        try:
                            receiver_user = User.objects.get(id=receiver.receiver_id.id)
                            family_relation = FamilyMember.objects.filter(
                                Q(
                                    sender_id=receiver.message_id.sender_id.id,
                                    receiver_id=receiver_user.id,
                                )
                                | Q(
                                    receiver_id=receiver.message_id.sender_id.id,
                                    sender_id=receiver_user.id,
                                )
                            ).first()
                            print(receiver_user, receiver)
                            receivers_data.append(
                                {
                                    "id": receiver.id,
                                    "fullname": receiver_user.fullname,
                                    "profile_pic_url": receiver_user.profile_pic_url,
                                    "receiver_id": receiver_user.id,
                                    "relation": (
                                        family_relation.receiver_relation
                                        if family_relation
                                        else None
                                    ),
                                    "created_at": receiver.created_at,
                                    "message_id": message.id,
                                }
                            )
                        except User.DoesNotExist:
                            continue

                else:
                    receivers_data = []
                # if user is sender
                # if message.sender_id.id == user.id:
                response_data["rows"].append(
                    {
                        "id": str(message.id),
                        "created_at": message.created_at,
                        "title": message.title,
                        "desc": message.desc,
                        "event_type": message.event_type,
                        "media_url": message.media_url,
                        "message_type": message.message_type,
                        "music_track": message.music_track,
                        "scheduled_date_time": message.scheduled_date_time,
                        "is_downloadable": message.is_downloadable,
                        "receivers": receivers_data,
                        "sender_id": str(message.sender_id.id),
                        "sender_fullname": message.sender_id.fullname,
                        "sender_profile_pic_url": message.sender_id.profile_pic_url,
                        "thumbnail_url": message.thumbnail_url,
                    }
                )
                # if user is receiver
            else:
                print(message.sender_id.id, "sender id")
                response_data["rows"].append(
                    {
                        "id": str(message.id),
                        "created_at": message.created_at, 
                        "title": message.title,
                        "desc": message.desc,
                        "event_type": message.event_type,
                        "media_url": message.media_url,
                        "message_type": message.message_type,
                        "music_track": message.music_track,
                        "scheduled_date_time": message.scheduled_date_time,
                        "is_downloadable": message.is_downloadable,
                        "receivers": [],
                        "sender_id": str(message.sender_id.id),
                        "sender_fullname": message.sender_id.fullname,
                        "sender_profile_pic_url": message.sender_id.profile_pic_url,
                        "thumbnail_url": message.thumbnail_url,
                    }
                )

        return json_response(
            success=True,
            status_code=status.HTTP_200_OK,
            message="You've got messages",
            result=response_data,
        )

    # except Exception as e:
    #     return json_response(
    #         success=False,
    #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #         message=ErrorConst.SOMETHING_WENT_WRONG,
    #         error=str(e),
    #     )


class push(APIView):
    # authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def post(self, request):

        device_token = (
            "fc518aee24690e198ca5d006ee227a6c1b17369e807ceececf0b805180f42d53"
        )
        message = "Hello, this is a test push notification"
        run_notification(device_token, message)

        return json_response(
            success=True, status_code=status.HTTP_200_OK, message="sent"
        )


def thumbnail(video_url):

    s3 = boto3.client(
        "s3",
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        region_name=os.getenv("AWS_S3_REGION_NAME"),
    )
    bucket_name = os.getenv("AWS_STORAGE_BUCKET_NAME")
    # AWS_custom_domain = os.getenv("AWS_S3_CUSTOM_DOMAIN")

    # s3_key = video_url.split(AWS_custom_domain)[1]
    from urllib.parse import urlparse
    parsed = urlparse(video_url)
    s3_key = parsed.path.lstrip('/')

    # Download to a temp file first
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mov") as tmp_file:
        s3.download_file(bucket_name, s3_key, tmp_file.name)
        tmp_file_path = tmp_file.name

    # Convert MOV to MP4 using ffmpeg-python
    mp4_filename = os.path.splitext(os.path.basename(s3_key))[0] + ".mp4"
    mp4_target_path = f"/tmp/{mp4_filename}"
    try:
        (
            ffmpeg.input(tmp_file_path)
            .output(mp4_target_path, vcodec="libx264", acodec="aac")
            .run(overwrite_output=True)
        )
    except Exception as e:
        print(f"Error converting MOV to MP4: {e}")
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)
        if os.path.exists(mp4_target_path):
            os.remove(mp4_target_path)
        print("Failed to convert MOV to MP4")
        return None

    # Optionally, remove the temp MOV file
    if os.path.exists(tmp_file_path):
        os.remove(tmp_file_path)

    # Get file size
    file_size = os.path.getsize(mp4_target_path)

    # Get duration using ffmpeg.probe
    try:
        probe = ffmpeg.probe(mp4_target_path)
        duration = float(probe["format"]["duration"])
    except Exception:
        duration = None
        return None

    # Generate thumbnail using ffmpeg-python
    thumbnail_path = os.path.splitext(mp4_target_path)[0] + "_thumbnail.jpg"
    thumbnail_s3_key = f"thumbnails/{os.path.basename(thumbnail_path)}"
    try:
        (
            ffmpeg.input(mp4_target_path, ss=1)  # Capture at 1 second
            .output(thumbnail_path, vframes=1)
            .run(overwrite_output=True)
        )

        # Upload thumbnail to S3
        s3.upload_file(
            thumbnail_path,
            bucket_name,
            thumbnail_s3_key,
            ExtraArgs={"ContentType": "image/jpeg"},
        )
        thumbnail_s3_url = f"https://{bucket_name}.s3.amazonaws.com/{thumbnail_s3_key}"
        if os.path.exists(mp4_target_path):
            os.remove(mp4_target_path)
        if os.path.exists(thumbnail_path):
            os.remove(thumbnail_path)
        return thumbnail_s3_url
    except Exception as e:
        thumbnail_path = None
        thumbnail_s3_url = None
        return None

    


class TestMessageView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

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
                message_type = request.data.get("message_type", MESSAGE_TYPE.POST)
                is_downloadable = request.data.get("is_downloadable", False)
                music_track = request.data.get("music_track", None)
                scheduled_date_time = request.data.get(
                    "scheduled_date_time", str(timezone.now())
                )
                on_date = request.data.get("on_date")
                upon_passing = request.data.get("upon_passing", False)
                message_receivers = request.data.get("message_receivers", None)

                print("scheduled_date_time", scheduled_date_time)

                if not scheduled_date_time:
                    scheduled_date_time = str(timezone.now())
                subscription = (
                    Subscriptions.objects.exclude(status="pending")
                    .filter(user_id=user.id)
                    .first()
                )
                # messages_count = Messages.objects.filter(sender_id=user.id).count()
                # if messages_count >= 3 and (
                #     (subscription is not None and subscription.status != "active")
                #     or subscription is None
                # ):
                #     return json_response(
                #         success=False,
                #         status_code=status.HTTP_200_OK,
                #         message=SocialConst.SUBSCRIPTION_REQUIRED_FOR_MESSAGE_CREATION,
                #         error=SocialConst.SUBSCRIPTION_REQUIRED_FOR_MESSAGE_CREATION,
                #     )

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
                notification_sent = False
                # 2025-05-26T08:26:00Z
                scheduled_dt = parser.parse(scheduled_date_time)
                if scheduled_dt <= timezone.now():
                    notification_sent = True
                

                message_data = {
                    "sender_id": user.id,
                    "title": title,
                    "desc": desc,
                    "event_type": event_type,
                    "media_url": media_url,
                    "scheduled_date_time": scheduled_date_time,
                    "upon_passing": upon_passing,
                    "message_type": message_type,
                    "music_track": music_track,
                    "is_downloadable": is_downloadable,
                    "notification_sent": notification_sent,
                    "thumbnail_url": None,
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
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=SocialConst.RECEIVER_NOT_FOUND,
                                error=SocialConst.RECEIVER_NOT_FOUND,
                            )

                        try:
                            member = FamilyMember.objects.filter(
                                Q(sender_id=user.id, receiver_mail=receiver_user.email)
                                | Q(
                                    sender_id=receiver_user.id, receiver_mail=user.email
                                )
                            )
                        except:
                            return json_response(
                                success=False,
                                status_code=status.HTTP_404_NOT_FOUND,
                                message=f"Receiver {receiver_user.fullname} is not a family member",
                                error=f"Receiver {receiver_user.fullname} is not a family member",
                            )

                message_serializer = MessageSerializer(data=message_data)
                if message_serializer.is_valid():
                    message_serializer.save()

                    message_id = message_serializer.data.get("id")
                    
                    if message_type == MESSAGE_TYPE.POST:
                        video_item = next((item for item in media_url if item["extension"] == "mov"), None)
                        if video_item:
                            threading.Thread(
                                target=threaded_thumbnail_and_update,
                                args=(message_id, video_item.get("media_url"))
                            ).start()
                            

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

                                receiver_user = User.objects.get(id=receiver_id)

                                body = f"Hey, {user.fullname} has sent you a new message. This will be unlocked on {formatted_date}"
                                if scheduled_dt <= timezone.now():
                                    body = f"Hey, {user.fullname} has sent you a new message."
                                notification_data = {
                                    "user_id": receiver_user.id,
                                    "notification_type": NotificationType.NEW_MESSAGE,
                                    "body": body,
                                }
                                notification_serializer = NotificationSerializer(
                                    data=notification_data
                                )
                                if notification_serializer.is_valid():

                                    notification_serializer.save()
                                try:
                                    # user_device = UserDevice.objects.filter(user_id = receiver_user.id).first()
                                    # device_token = user_device.device_token
                                    # message = body
                                    # run_notification(device_token, message)

                                    user_device = UserDevice.objects.filter(
                                        user_id=receiver_user.id
                                    )
                                    # .order_by('-updated_at').first()

                                    for device in user_device:
                                        device_token = device.device_token
                                        message = body
                                        threading.Thread(
                                            target=run_notification,
                                            args=(device_token, message)
                                        ).start()
                                except:
                                    pass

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