from django.apps import AppConfig


class IdUserConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'id_user'

    def ready(self):
        from .signals import (
            clean_media_on_delete,
        )