import json
from channels.generic.websocket import WebsocketConsumer
from asgiref.sync import async_to_sync

class DashboardConsumer(WebsocketConsumer):

    def connect(self):
        async_to_sync(self.channel_layer.group_add)(
            'dashboard',
            self.channel_name
        )

        self.accept()

    def disconnect(self, close_code):
        async_to_sync(self.channel_layer.group_discard)(
            'dashboard',
            self.channel_name
        )

    def receive(self, text_data):
        pass

    def dashboard_update(self, text_data):
        data = text_data.get('data', None)

        if data:
            self.send(text_data=json.dumps(data))