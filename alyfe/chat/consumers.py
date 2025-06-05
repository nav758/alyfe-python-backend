# social/consumers.py
from channels.generic.websocket import AsyncWebsocketConsumer
import json
from channels.db import database_sync_to_async
from chat.models import ChatRoom, MessageDeliveryStatus, MessageMedia
from utils.utilities import send_apns_notification
from users.models import User, UserDevice
import httpx
import time
from django.core.cache import cache
import uuid
import asyncio
from django.utils import timezone
from django.db.models import Q, Prefetch
from urllib.parse import parse_qs
from uuid import UUID

from dotenv import load_dotenv
import os

load_dotenv()

class ChatConsumer(AsyncWebsocketConsumer):
    server_host = os.getenv("SERVER_HOST")

    @database_sync_to_async
    def get_user_chatrooms(self, user):
        return list(ChatRoom.objects.filter(Q(participants=user)))

    async def connect(self):
        print("Websocket connection connecting...")
        self.user = self.scope['user']
        query_params = parse_qs(self.scope['query_string'].decode('utf-8'))
        token = query_params.get('token', [None])[0]  
        api_key = query_params.get('api_key', [None])[0]  
        self.headers = {
            "authorization":token,
            "x-api-key":api_key,
        }
        print("Connecting : ", self.user)
        await self.accept()
        print("Connected : ", self.user)
        try:
            # deleted_entries = await database_sync_to_async(lambda: ChatRoom.objects.all().delete())()
            # deleted_entries = await database_sync_to_async(lambda: Message.objects.all().delete())()

            self.user_rooms = await self.get_user_chatrooms(self.user)
            print("Rooms : ", self.user_rooms, self.channel_layer, self.channel_name)
            
            # Exclude that room in which user blocks someone
            await asyncio.gather(*[
                self.channel_layer.group_add(f"chat_{room.id}", self.channel_name)
                for room in self.user_rooms
            ], return_exceptions=True)

            self.user_group = f"user_{self.user.id}"
            await self.channel_layer.group_add(self.user_group, self.channel_name)
            
            delivered_status = await self.handle_message_status(status="delivered", rooms=self.user_rooms, user_id=self.user.id)
            # print("Delivering status : ", delivered_status)
            if delivered_status:
                # print("************************** Delivering status updated **************************")
                await asyncio.gather(*[
                    self.channel_layer.group_send(
                        f"chat_{room.id}",
                        {
                            'type': 'update_message_status',
                            # 'message_id': message_id,  # Read all messages by given receiver
                            'status': 'delivered',
                            'receiver_id': str(self.user.id),
                            'room_id': str(room.id),
                        }
                    ) 
                    for room in self.user_rooms
                ], return_exceptions=True)

            await asyncio.gather(*[
                self.channel_layer.group_send(
                f"chat_{room.id}", 
                {
                    'type': 'update_online_status',
                    'status': "online",
                    'user': str(self.user.id),
                }
            )
                for room in self.user_rooms
            ], return_exceptions=True)

            await self.send(text_data=json.dumps({
                'message': f"User joined the conversations"
            }))

        except User.DoesNotExist:
        # If user doesn't exist, send an error message and close the connection
            print("User does not exist")
            await self.send(text_data=json.dumps({
                'error': f"User does not exist."
            }))
            
            await self.close()

    async def disconnect(self, close_code):
        # Update status of users in db
        if hasattr(self, 'user_rooms'):
            await asyncio.gather(*[
                self.channel_layer.group_discard(f"chat_{room.id}",self.channel_name)
                for room in self.user_rooms
            ], return_exceptions=True)
            # cache.delete(f"{self.user.id}_channel_name")
            # cache.delete(f"{self.user.id}_active_room")
            print("Disconnected from websocket connection")
            await asyncio.gather(*[
                self.channel_layer.group_send(
                f"chat_{room.id}", 
                {
                    'type': 'update_online_status',
                    'status': 'offline',
                    'user': str(self.user.id),
                }
            )
                for room in self.user_rooms
            ], return_exceptions=True)
            return 
        else:
            print("No user rooms found")

    async def receive(self, text_data):
        # print(text_data)
        text_data_json = json.loads(text_data)
        print("Data : ",text_data_json)
        user_ids = text_data_json.get('user_ids', [])
        chatroom_id = text_data_json.get('room_id', None)
        event_type = text_data_json.get('type', None)
        # action = text_data_json.get('action')
        typing = text_data_json.get('typing', None)
        # receive acknowledgement of message from receiver

        if event_type == "ping_pong":
            await asyncio.gather(*[
                self.channel_layer.group_send(
                f"chat_{room.id}", 
                {
                    'type': 'update_online_status',
                    'status': 'online',
                    'user': str(self.user.id),
                }
            )
                for room in self.user_rooms
            ], return_exceptions=True)
            return 

        if event_type == "user_status":
            user_status = text_data_json.get('user_status', None)
            await asyncio.gather(*[
                self.channel_layer.group_send(
                f"chat_{room.id}", 
                {
                    'type': 'update_online_status',
                    'status': user_status,
                    'user': str(self.user.id),
                }
            )
                for room in self.user_rooms
            ], return_exceptions=True)
            return 

        response = None
        if chatroom_id is None:
            # need user_ids here
            response = await self.get_or_create_conversation(user_ids)
            print("Conversation response : ", response)
            if response["success"]:
                chatroom_id = response["result"]['id']
            else:
                await self.send(text_data=json.dumps({
                    'success': response['success'],
                    'status': response['status'],
                    'result': response['result'],
                    'message': response['message'],
                    'error': response['error'],
                    'time': response['time'],
                }))

        user_ids = await database_sync_to_async(lambda: [str(uid) for uid in ChatRoom.objects.get(id=chatroom_id).participants.values_list('id', flat=True)])()
        self.room_group_name = f"chat_{chatroom_id}"
        receivers_ids = [id for id in user_ids if id != str(self.user.id)]
        # Use this when user open particular chat so activate that user on particular chat 
        if event_type in ['open_room', 'close_room']:
            await self.handle_room_open_close(event_type, room_id=chatroom_id, receivers_ids=receivers_ids)  

        elif typing == True or typing == False:
            await asyncio.gather(*[
                self.channel_layer.group_send(
                f"user_{id}",  # User B's channel name
                {
                    'type': 'typing',
                    'is_typing': typing,
                    'sender': str(self.user.id),
                }
            )
                for id in receivers_ids
            ], return_exceptions=True)

        elif event_type == "acknowledgement":
            message_status = text_data_json.get('status', None)
            sender = text_data_json.get('sender', None)
            print("Acknowledgement sent to sender about message", message_status, sender)
            is_status = await self.handle_message_status(status=message_status, rooms=[chatroom_id], user_id=str(self.user.id))
            print("Status : ",is_status)
            if is_status:
                await self.channel_layer.group_send(
                    f"user_{sender}",
                    {
                        'type': 'update_message_status',
                        # 'message_id': message_id,  # Read all messages by given receiver
                        'status': message_status,
                        'receiver_id': str(self.user.id),
                        'room_id': chatroom_id,
                    }   
                )

        else:
            message = text_data_json.get('message', None)
            media_url = text_data_json.get('media_url', None)
            message_type = text_data_json.get('message_type', "text") 
            media_type = text_data_json.get('media_type', None) 
            "Resolve this issue"
            await self.handle_message_event(message, message_type, media_type, media_url, response, chatroom_id, user_ids, receivers_ids=receivers_ids)  
            # await self.handle_message_event(message, chatroom_id, user_ids, receivers_ids=receivers_ids)  

    async def update_online_status(self, event):
        await self.send(text_data=json.dumps({
            'type': 'update_user_status',
            'status': event['status'],
            'user': event['user'],
        }))

    async def handle_room_open_close(self, event_type, room_id, receivers_ids):
        if event_type == "open_room":
            room = await database_sync_to_async(ChatRoom.objects.filter)(id=room_id)
            is_read = await self.handle_message_status(status="read", rooms=room, user_id=self.user.id)
            print("Read : ", receivers_ids)
            if is_read:
                await asyncio.gather(*[
                    self.channel_layer.group_send(
                        f"user_{id}",
                        {
                            'type': 'update_message_status',
                            'status': 'read',
                            'receiver_id': str(self.user.id),
                            'room_id': room_id,
                        }
                    ) 
                    for id in receivers_ids
                ], return_exceptions=True)
            return
        elif event_type == "close_room":
            return
        
    async def update_message_status(self, event):
        await self.send(text_data=json.dumps({
            'type': 'update_message_status',
            # 'message_id': event['message_id'],
            'status': event['status'],
            'receiver_id': event['receiver_id'],
            'room_id': event['room_id'],
        }))
        
    async def join_chat_room(self, event):
        room_id = event["room_id"]
        await self.channel_layer.group_add(f"chat_{room_id}", self.channel_name)

    # async def handle_message_event(self, message, response, chatroom_id, user_ids,receivers_ids):
    async def handle_message_event(self, message, message_type, media_type, media_url, response, chatroom_id, user_ids,receivers_ids):
        """Pending task(when user do first message then how to join the receiver to that group)"""
        """ Test this case """
        if response is not None and response['status'] == 201:
            # print("Chatroom created : ", chatroom_id)
            await self.channel_layer.group_add(f"chat_{chatroom_id}", self.channel_name)
            await asyncio.gather(*[
                self.channel_layer.group_send(
                    f"user_{id}",
                    {
                        "type": "join_chat_room",
                        "room_id": chatroom_id,
                    }
                )
                for id in receivers_ids
            ], return_exceptions=True)

            await asyncio.sleep(0.2)

        # call save message api and resume for True result else send error 
        message_data = {
            "users": user_ids,
            "room_id": chatroom_id,
            "sender": str(self.user.id),
            "message": message,
            "message_type": message_type,
            "media_type": media_type,
            "media_url": media_url,
        }
        print("Calling message api")
        message_response = await self.send_message(message_data)
        print("Message : ",message_response)

        # Send message here before api response and if response is False call delete_message event otherwise don't touch anything
        if message_response['success']:
            # print("Message : ",message_response['result'])
            # message_media = await database_sync_to_async(lambda: list(MessageMedia.objects.filter(message_id=message_response['result']['id'])))()
            # message_media = [
            #     {
            #         'id': str(media.id),
            #         'media_url': media.media_url,
            #         'media_type': media.media_type,
            #     }
            #     for media in message_media
            # ]
            # Don't send message and notification to that user who block you
            # Currently i broadcast the message means block user also get message in socket but i have to correct this
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message,
                    'message_id': message_response['result']['id'],
                    'message_type': message_type,
                    # 'media_type': media_type,
                    # 'message_media': message_media,
                    'sender' : self.user,
                    'created_at': message_response['result']['created_at'],
                    'room_id': chatroom_id,
                }
            )
            # Notify the sender about delivery
            # Message broadcast to group
            await self.channel_layer.send(
                self.channel_name,
                {
                    'type': 'update_message_status',
                    'status': 'sent',
                    'receiver_id': "",
                    'room_id': chatroom_id,
                }
            )
            for id in receivers_ids:
                asyncio.create_task(self.handle_message_notification(sender_id=str(self.user.id), receiver_id=id))

        else:
            await self.send(text_data=json.dumps({
                'success': message_response['success'],
                'status': message_response['status'],
                'result': message_response['result'],
                'message': message_response['message'],
                'error': message_response['error'],
                'time': message_response['time'],
            }))
            # Send this event to another user when message api not runs successfully
            # if len(receiver_channel_names) > 0:
            #     asyncio.gather(*[
            #         self.channel_layer.send(
            #             receiver_channel_name,  # User B's channel name
            #             {
            #                 "type": "delete_message",
            #                 "temp_id": temp_id,
            #                 "reason": "Message failed to deliver"
            #             }
            #         )
            #         for receiver_channel_name in receiver_channel_names
            #     ], return_exceptions=True)
            # Broadcast delete_message event in channel_group
            # await self.channel_layer.group_send(
            #     self.room_group_name,
            #     {
            #         "type": "delete_message",
            #         "temp_id": temp_id,
            #         "reason": "Message failed to deliver"
            #     }
            # )


    async def handle_message_notification(self, sender_id, receiver_id):
        await asyncio.sleep(3)
        message_list = await database_sync_to_async(
            lambda: list(
                MessageDeliveryStatus.objects.select_related("user").filter(
                   Q(user__id=receiver_id) & Q(read_at__isnull=True)
                )
            )
        )()
        if not message_list:
            return

        body = f"{self.user.fullname} has sent you a message"

        # Send push notification to all devices of the receiver
        try:
            # user_devices = UserDevice.objects.filter(user_id=receiver_id)
            user_devices = await database_sync_to_async(
                lambda: list(
                    UserDevice.objects.filter(user_id=receiver_id)
                )
            )()
            for device in user_devices:
                await self.run_notification(device.device_token, body)
                print(f"Chat message notification sent to {receiver_id}")
        except Exception as e:
            print(f"Push notification failed for user {receiver_id}: {str(e)}")

    async def run_notification(self, device_token, message):
        try:
            await send_apns_notification(device_token, message)
        except Exception as e:
            print(f"Error running notification: {e}")

        
    async def send_message_notification(self, event):
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'message': f"New message from {event['sender']}",
        }))

    # Optimize this by using some technique or optimize updating query if there are large datasets
    @database_sync_to_async
    def handle_message_status(self, status, rooms, user_id):
        user_uuid = UUID(str(user_id))
        # rooms = [
        #     room.id if isinstance(room, ChatRoom) else str(room)
        #     for room in rooms
        # ]
        # valid_rooms = []
        # rooms_qs = ChatRoom.objects.filter(id__in=rooms).prefetch_related(
        #     Prefetch('participants', queryset=User.objects.only('id'))
        # )
        # # blocked_senders = set(BlockList.objects.filter(blocker=user_id).values_list('blocked_id', flat=True))
        # print("Change messages status", rooms_qs)
        # for room in rooms_qs:
        #     if room.is_group_chat:
        #         valid_rooms.append(room)
        #     else:
        #         valid_rooms.append(room)
        #         participant_ids = [uid for uid in room.participants.values_list('id', flat=True) if uid != user_id]
        #         # if not blocked_senders.intersection(participant_ids):
        #         #     valid_rooms.append(room)

        rooms_ids = [str(room.id) if isinstance(room, ChatRoom) else str(room) for room in rooms]
        messages = MessageDeliveryStatus.objects.filter(
            message__room__id__in=rooms_ids, user=user_id
        )
                
        # messages = MessageDeliveryStatus.objects.filter(message__room__in=rooms_ids, user=user_uuid)
        if not messages.exists():
            return False  
        
        if status == "delivered":
            messages = messages.filter(delivered_at__isnull=True)
            messages = messages.update(delivered_at=timezone.now(), status='delivered')
            print("Messages status changes successfully")
            return messages > 0
        elif status == "read":
            messages = messages.filter(read_at__isnull=True)
            messages = messages.update(delivered_at=timezone.now(), read_at=timezone.now(), status='read')
            return messages > 0
        
        return False

    # For syncing message if message sent through websocket and api runs parallely
    async def delete_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'delete_message',
            'temp_id': event['temp_id'],
            'reason': event.get('reason', 'Message deleted')
        }))

    async def send_message(self, message_data):

        async with httpx.AsyncClient() as client:
            # try:
                print("Calling message api")
                data = message_data
                headers = dict(self.headers) 
                
                headers = {
                    'Authorization': headers['authorization'],  
                    'X-API-KEY': headers['x-api-key'],  
                    'Content-Type': 'application/json',    
                }

                response = await client.post(f'{self.server_host}/api/v1/chat/message/', json=data, headers=headers, timeout=30.0)

                api_data = response.json()
                return api_data  

            # except httpx.RequestError as e:
            #     return {
            #         'success': False,
            #         'status': 500,
            #         'result': {},
            #         'message': "Something went wrong in websocket",
            #         'error': "Something went wrong in websocket",
            #         'time': time.time()*1000,
            #     }

    async def typing(self, event):
    # Notify all users in the conversation group that someone is typing
        sender = event['sender']
        is_typing = event['is_typing']

        await self.send(text_data=json.dumps({
            'typing': is_typing,
            'sender': sender,
        }))

    async def chat_message(self, event):
        message = event['message']
        message_id = event['message_id']
        # message_type = event['message_type']
        # message_media = event['message_media']
        sender = event['sender']
        room_id = event['room_id']
        created_at = event['created_at']

        await self.send(text_data=json.dumps({
            'type': "new_message",
            'id': message_id,
            'message': message,
            'sender' : {
                "id": str(sender.id),
                "name": sender.fullname,
                "profile_pic_url": sender.profile_pic_url,
            },
            'room_id': room_id,
            'created_at': created_at,
        }))
    
    async def get_or_create_conversation(self, user_ids):

        async with httpx.AsyncClient() as client:
            # try:
                
                data = {'user_ids': user_ids}
                headers = dict(self.headers) 
                
                headers = {
                    'Authorization': headers['authorization'],  
                    'X-API-KEY': headers['x-api-key'],  
                    'Content-Type': 'application/json',    
                }

                response = await client.post(f'{self.server_host}/api/v1/chat/conversation/', json=data, headers=headers, timeout=30.0)

                print("Data : ", response)
                api_data = response.json()
                # print("Data : ",api_data)
                return api_data  

            # except httpx.RequestError as e:
            #     return {
            #         'success': False,
            #         'status': 500,
            #         'result': {},
            #         'message': "Something went wrong in websocket",
            #         'error': "Something went wrong in websocket",
            #         'time': time.time()*1000,
            #     }

