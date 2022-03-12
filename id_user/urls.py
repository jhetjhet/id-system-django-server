from cgitb import lookup
from posixpath import basename
from django.urls import path, re_path, include
from rest_framework_nested import routers
from .views import (
    EventViewsets,
    EventParticipantViewsets,
    EventDetailViewsets,
    IDUserViewsets, 
    id_user_dashboard_view,
)

id_user_router = routers.SimpleRouter()
id_user_router.register('iduser', IDUserViewsets)

event_router = routers.SimpleRouter()
event_router.register('events', EventViewsets)

event_participant_router = routers.NestedSimpleRouter(event_router, r'events', lookup='event')
event_participant_router.register(r'participants', EventParticipantViewsets, basename='event-participants')

event_detail_router = routers.NestedSimpleRouter(event_router, r'events', lookup='event')
event_detail_router.register(r'eventdetails', EventDetailViewsets, basename='event-details')

urlpatterns = [
    path('dashboard/', id_user_dashboard_view, name='dashboard'),
    path(r'', include(id_user_router.urls)),
    path(r'', include(event_router.urls)),
    path(r'', include(event_participant_router.urls)),
    path(r'', include(event_detail_router.urls)),
]