from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from .models import IDUser

from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .dashboard import get_dashboard

@receiver(post_delete, sender=IDUser)
def clean_media_on_delete(instance, **kwargs):
    instance.personal_info.photo.delete(save=False)
    instance.personal_info.signature.delete(save=False)

# @receiver(post_save, sender=IDUser)
# @receiver(post_delete, sender=IDUser)
# def update_dashboard_on_user_create_delete(instance, **kwargs):
#     channel_layer = get_channel_layer()
#     data = get_dashboard()
#     async_to_sync(channel_layer.group_send)('dashboard', {
#         'type': 'dashboard.update',
#         'data': data,
#     })