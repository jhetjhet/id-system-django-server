from django.urls import path
from rest_framework import routers
from .views import IDUserViewsets, id_user_dashboard_view

router = routers.SimpleRouter()

router.register('iduser', IDUserViewsets)

urlpatterns = [
    path('dashboard/', id_user_dashboard_view, name='dashboard'),
]

urlpatterns += router.urls