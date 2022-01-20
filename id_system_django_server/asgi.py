"""
ASGI config for id_system_django_server project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/3.2/howto/deployment/asgi/
"""

import os

from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
import id_user.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'id_system_django_server.settings')

application = get_asgi_application()
# application = ProtocolTypeRouter({
#     "http": get_asgi_application(),
#     "websocket": AuthMiddlewareStack(
#         URLRouter(
#             id_user.routing.websocket_urlpatterns
#         )
#     ),
# })
