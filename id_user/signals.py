from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.conf import settings
from django.core.files.storage import default_storage
from pathlib import Path
from .models import (
    IDUser,
    PersonalInformation,
)

from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .dashboard import get_dashboard

@receiver(post_delete, sender=PersonalInformation)
def clean_media_on_delete(instance, **kwargs):
    if instance.photo:
        instance.photo.delete(save=False)
    if instance.signature:
        instance.signature.delete(save=False)
    personal_info_base_media_folder = f'media/{instance.iduser.id}'
    personal_info_base_media_photo_folder = f'{personal_info_base_media_folder}/photos'
    default_storage.delete(personal_info_base_media_photo_folder)
    default_storage.delete(personal_info_base_media_folder)

# @receiver(post_save, sender=IDUser)
# @receiver(post_delete, sender=IDUser)
# def update_dashboard_on_user_create_delete(instance, **kwargs):
#     channel_layer = get_channel_layer()
#     data = get_dashboard()
#     async_to_sync(channel_layer.group_send)('dashboard', {
#         'type': 'dashboard.update',
#         'data': data,
#     })