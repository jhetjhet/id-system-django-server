from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import IDUser

@receiver(post_delete, sender=IDUser)
def clean_media_on_delete(instance, **kwargs):
    instance.personal_info.photo.delete(save=False)
    instance.personal_info.signature.delete(save=False)