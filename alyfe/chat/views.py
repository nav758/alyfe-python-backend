from rest_framework import status
from rest_framework.views import APIView
from .models import (
    ChatRoom,
    ChatMessage,
    MessageDeliveryStatus,
    ChatParticipant,
    MessageMedia,
)
from users.models import User, Guardians
from .serializers import ChatRoomSerializer, MessageSerializer
from middleware.authenticate import (
    APIKeyAuthentication,
    TokenAuthentication,
    IsUserAlive,
)
from utils.utilities import json_response, CheckValidations
from utils.constantsMessages import ErrorConst, UserErrorConst
from django.db.models.functions import TruncDate
from django.db.models import Q, Count, Prefetch
from collections import defaultdict
from django.db import transaction
from django.core.exceptions import ValidationError
import math
from django.core.paginator import Paginator, EmptyPage
from socials.models import FamilyMember
from socials.serializers import FamilyMemberSerializer
from utils.constantsMessages import UserErrorConst, ErrorConst, SocialConst
from datetime import datetime, timezone
from dateutil import parser


class ChatRoomView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user_id = request.cur_user.id

            if not User.objects.filter(id=user_id).exists():
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message=UserErrorConst.USER_NOT_FOUND,
                    error=UserErrorConst.USER_NOT_FOUND,
                )

            conversations = (
                ChatRoom.objects.filter(participants=user_id)
                .select_related("last_message")
                .prefetch_related(
                    Prefetch(
                        "participants",
                        queryset=User.objects.only(
                            "id", "fullname", "email", "profile_pic_url"
                        ),
                    )
                )
                .order_by("-updated_at")
            )

            if len(conversations) > 0:
                response_data = [
                        {
                            "id": conversation.id,
                            "participants": (
                                {
                                    "id": participant.id,
                                    "fullname": participant.fullname,
                                    "email": participant.email,
                                    "profile_pic": participant.profile_pic_url,
                                }
                                if (
                                    participant := conversation.participants.exclude(
                                        id=user_id
                                    ).first()
                                )
                                else {}
                            ),
                            "last_message": (
                                {
                                    "id": conversation.last_message.id,
                                    "text": conversation.last_message.message,
                                    "created_at": conversation.last_message.created_at,
                                }
                                if conversation.last_message
                                else None
                            ),
                            "unread_message_count": MessageDeliveryStatus.objects.filter(
                                message__room__id=conversation.id, read_at__isnull = True
                            ).exclude(message__sender_id = user_id).count(),
                            "created_at": conversation.created_at,
                        }
                        for conversation in conversations
                    ]
                
                return json_response(
                    status_code=status.HTTP_200_OK,
                    result=response_data,
                    message="ChatRoom list fetched successfully",
                    error="",
                )
            else:
                return json_response(
                    status_code=status.HTTP_200_OK,
                    result=[],
                    message="No conversation for this user",
                    error="",
                )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def post(self, request):
        try:
            # If conversation exist then return otherwise make new one bw users
            is_group_chat = request.data.get("is_group_chat", False)
            group_name = request.data.get("group_name", None)
            group_icon = request.data.get("group_icon", None)
            description = request.data.get("description", None)
            user_ids = request.data.get("user_ids", None)

            sender = request.cur_user

            if is_group_chat and group_name is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Group name is required",
                    error="Group name is required",
                )

            if user_ids is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Please send the users list.",
                    error="Please send the users list.",
                )

            # Ensure exactly 2 users are provided
            if len(user_ids) < 2:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Provide atleast two users.",
                    error="Provide atleast two users.",
                )

            # Check if the user IDs are valid
            try:
                users = User.objects.filter(id__in=user_ids)
                if len(users) < 2:
                    raise User.DoesNotExist()
            except (ValueError, ValidationError, User.DoesNotExist):
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Invalid user IDs.",
                    error="Invalid user IDs.",
                )

            # Change this for one to one and group chat
            chatroom = None
            chatroom_status = status.HTTP_200_OK
            # If same users trying to make diff group then currently they can't
            chatrooms = (
                ChatRoom.objects.annotate(
                    matched_users=Count(
                        "participants", filter=Q(participants__in=users), distinct=True
                    ),
                    total_users=Count("participants", distinct=True),
                )
                .filter(matched_users=len(users), total_users=len(users))
                .first()
            )

            if chatrooms:
                chatroom = chatrooms
                print("ChatRoom Found")

            if not chatroom:
                chatroom_data = {
                    "name": group_name,
                    "is_group_chat": is_group_chat,
                    "group_icon": group_icon,
                    "description": description,
                }
                chatroom = ChatRoom.objects.create(**chatroom_data)
                participant_entries = [
                    ChatParticipant(
                        chatroom=chatroom,
                        user=user,
                        role=(
                            "admin"
                            if is_group_chat and user.id == sender.id
                            else "member"
                        ),
                    )
                    for user in users
                ]

                # Bulk insert in one DB hit
                ChatParticipant.objects.bulk_create(participant_entries)
                # chatroom.participants.set(users)
                print("New conversation created")
                chatroom_status = status.HTTP_201_CREATED

            conversation_data = ChatRoomSerializer(chatroom).data
            # print(conversation_data)
            response_data = {
                "id": conversation_data["id"],
                "participants": [
                    {
                        "id": participant["id"],
                        "fullname": participant["fullname"],
                        "email": participant["email"],
                    }
                    for participant in conversation_data["participants"]
                ],
            }

            return json_response(
                status_code=chatroom_status,
                success=True,
                result=response_data,
                message="ChatRoom fetch successfully",
                error="",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class MessageView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user = request.cur_user
            conversation_id = request.query_params.get("conversation_id", None)
            timestamp = request.query_params.get("timestamp", None)
            if timestamp is None or timestamp == "":
                timestamp = datetime.now(timezone.utc)
            else:
                timestamp = parser.isoparse(timestamp)
            # print(timestamp)
            page_size = int(request.query_params.get("page_size", 20))

            if conversation_id is None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="ChatRoom id can't be empty or null",
                    error="ChatRoom id can't be empty or null",
                )

            if not User.objects.filter(id=user.id).exists():
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="User does not exist",
                    error="User does not exist",
                )

            if not ChatRoom.objects.filter(id=conversation_id).exists():
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="ChatRoom does not exist",
                    error="ChatRoom does not exist",
                )

            messages = (
                ChatMessage.objects.filter(room=conversation_id, created_at__lt=timestamp)
                .select_related("sender", "room")
                .order_by("-created_at")
                .prefetch_related(
                    Prefetch(
                        "messagedeliverystatus_set",
                        queryset=MessageDeliveryStatus.objects.select_related("user"),
                        to_attr="delivery_statuses",
                    )
                )
                .annotate(date=TruncDate("created_at"))
            )
            print("MEssages : ",messages)
            messages = messages[:page_size][::-1]

            # grouped_data = defaultdict(lambda: {})
            message_response = []

            for message in messages:
                message_data = {
                    "id": message.id,
                    "message": message.message,
                    "sender": {
                        "id": message.sender.id,
                        "name": message.sender.fullname,
                        "profile_pic_url": message.sender.profile_pic_url,
                    },
                    "receivers_status": {
                        "id": message.delivery_statuses[0].user.id,
                        "delivered_at": message.delivery_statuses[0].delivered_at,
                        "read_at": message.delivery_statuses[0].read_at,
                        "status": message.delivery_statuses[0].status,
                    },
                    "room_id": conversation_id,
                    "created_at": message.created_at,
                }
                message_response.append(message_data)
                # date = message.date.strftime("%Y-%m-%d")
                # if date not in grouped_data:
                #     grouped_data[date] = []
                # grouped_data[date].append(message_data)

            return json_response(
                status_code=status.HTTP_200_OK,
                result={
                    "rows": message_response,
                    "timestamp": timestamp,
                    "page_size": page_size,
                    # "total_pages": paginator.num_pages,
                    # "total_items": paginator.count,
                    # "current_page": page.number,
                },
                message="Messages list fetched successfully",
            )

        except ChatRoom.DoesNotExist:
            return json_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                success=False,
                result={},
                message="Room id does not exist",
                error="Room id does not exist",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )

    def post(self, request):
        try:
            sender = request.cur_user
            data = request.data
            room_id = data.get("room_id", None)
            message_text = data.get("message", None)
            message_type = data.get("message_type", "text")
            media_url = data.get("media_url", None)
            media_type = data.get("media_type", "text")
            users = data.get("users", None)

            if not User.objects.filter(id=sender.id).exists():
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="User does not exist",
                    error="User does not exist",
                )

            if message_type == "text" and message_text == None:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Can't send an empty message",
                    error="Can't send an empty message",
                )

            if message_type == "media" and len(media_url) == 0 and len(media_type) == 0:
                return json_response(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    success=False,
                    result={},
                    message="Can't send an empty message",
                    error="Can't send an empty message",
                )

            # Add validation to check type of media url and media type must be list
            with transaction.atomic():
                message_data = {
                    "sender": sender.id,
                    "room": room_id,
                    "message": message_text,
                    "message_type": message_type,
                }
                message_serializer = MessageSerializer(data=message_data)
                print("Media type : ", media_type)
                if message_serializer.is_valid():
                    message_serializer.save()
                    # Make media entry in media model
                    if media_type and media_url:
                        message_media_data = [
                            MessageMedia(
                                message_id=message_serializer.data["id"],
                                media_url=url,
                                media_type=type,
                            )
                            for url, type in zip(media_url, media_type)
                        ]
                        MessageMedia.objects.bulk_create(message_media_data)
                    # Make delivery entries for all receivers for particular msg
                    delivery_status_data = [
                        MessageDeliveryStatus(
                            message_id=message_serializer.data["id"], user_id=user_id
                        )
                        for user_id in users
                        if user_id
                        != str(
                            sender.id
                        )  # I have an doubt that whether i have to create entries for all users including sender or only receivers which received the message in conversation chat
                    ]
                    MessageDeliveryStatus.objects.bulk_create(delivery_status_data)
                    room = ChatRoom.objects.get(id=room_id)
                    room_serializer = ChatRoomSerializer(
                        room,
                        data={"last_message": message_serializer.data["id"]},
                        partial=True,
                    )
                    if room_serializer.is_valid():
                        room_serializer.save()
                        # response_data = {
                        #     'id': message_serializer.data['id'],
                        #     'sender': message_serializer.data['sender'],
                        #     'chatroom': message_serializer.data['room'],
                        #     'message': message_serializer.data['message'],
                        # }
                        # jbjshd
                        return json_response(
                            status_code=status.HTTP_201_CREATED,
                            result=message_serializer.data,
                            message="Message saved successfully",
                        )
                    else:
                        return json_response(
                            success=False,
                            message="Last Message not save properly in conversation",
                            error=message_serializer.errors,
                            result={},
                            status_code=status.HTTP_400_BAD_REQUEST,
                        )
                else:
                    return json_response(
                        success=False,
                        message="Message not make properly",
                        error=message_serializer.errors,
                        result={},
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                result={},
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class ChatMembersView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]
    permission_classes = [IsUserAlive]

    def get(self, request):
        try:
            user = request.cur_user
            user_name = request.query_params.get("name", None)

            # Fetch members where the user is the sender
            sent_members_queryset = FamilyMember.objects.filter(
                sender_id=user.id, status="accepted"
            )

            # Fetch members where the user is the receiver
            received_members_queryset = FamilyMember.objects.filter(
                receiver_mail=user.email, status="accepted"
            )

            if user_name:
                sent_members_queryset = sent_members_queryset.filter(
                    receiver_id__fullname__icontains=user_name
                )
                received_members_queryset = sent_members_queryset.filter(
                    sender_id__fullname__icontains=user_name
                )

            # Combine both querysets
            combined_queryset = sent_members_queryset | received_members_queryset
            combined_queryset_response = [
                relation
                for relation in combined_queryset
                if not ChatRoom.objects.filter(participants=relation.sender_id)
                .filter(participants=relation.receiver_id)
                .exists()
            ]

            if not combined_queryset.exists():
                return json_response(
                    success=True,
                    status_code=status.HTTP_200_OK,
                    message=SocialConst.FAMILY_MEMBERS_NOT_FOUND,
                    result=[],
                )

            # Serialize the combined queryset
            member_serializer = FamilyMemberSerializer(
                combined_queryset_response, many=True
            )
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

                if member_obj:
                    enriched_member_data.append(member_obj)

            return json_response(
                success=True,
                status_code=status.HTTP_200_OK,
                message="Chat members fetched successfully",
                result=enriched_member_data,
            )

        except Exception as e:
            return json_response(
                success=False,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message=ErrorConst.SOMETHING_WENT_WRONG,
                error=str(e),
            )


class UserProfileView(APIView):
    authentication_classes = [APIKeyAuthentication, TokenAuthentication]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id", None)
            print(user_id)

            if user_id is None:
                return json_response(
                    status_code=status.HTTP_404_NOT_FOUND,
                    success=False,
                    message="User id can't be empty or null",
                )

            user = User.objects.get(id=user_id)
            print(user)

            # friends_count = Friendship.objects.filter(sender=user).count()
            # bookmark_count = Bookmark.objects.filter(user_id=user.id).count()
            response_data = {
                "id": user.id,
                "fullname": user.fullname,
                "username": user.username,
                "profile_pic_url": user.profile_pic_url,
                "is_private": user.is_private,
                # "friends": 100,
                # "bookmarks": bookmark_count,
            }
            return json_response(
                status_code=status.HTTP_200_OK,
                result=response_data,
                message="User details fetched successfully",
            )

        except User.DoesNotExist:
            return json_response(
                status_code=status.HTTP_404_NOT_FOUND,
                success=False,
                message="User not found",
                error="User not found",
            )

        except Exception as e:
            return json_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                success=False,
                message="Something went wrong",
                error=str(e),
            )
