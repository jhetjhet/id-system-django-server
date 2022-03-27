from codecs import lookup_error
from rest_framework import (
    mixins,
    viewsets, 
    filters,    
)
from rest_framework.serializers import ValidationError
from .models import (
    CONTROL_NUMBER_PATTERN,
    Event,
    EventDetail,
    EventParticipant,
    IDUser,
)
from .serializers import (
    EventDetailSerializer,
    EventSerializer,
    EventParticipantSerializer,
    IDUserSerializer,
)
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, redirect
from django.conf import settings
from pathlib import Path

from django.http import FileResponse, response, Http404
from django.db.models import Count

import requests
import re
from rest_framework import permissions
from PIL import Image
from .utils import (
    FraternalEaglePHID,
    generate_qr_for_user,
    add_watermark,
    image_to_byte_io,
)
import uuid

class EventViewsets (viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    filter_backends = (
        filters.OrderingFilter,
        filters.SearchFilter,
    )
    ordering_fields = (
        'id',
        'title',
        'date_start',
        'date_end',
        'participants_count',
    )
    search_fields = (
        'id',
        'title',
    )
    # permission_classes = (
    #     permissions.IsAuthenticated,
    # )

    def get_queryset(self):
        query = super(EventViewsets, self).get_queryset()
        if not {'participants_count', '-participants_count'}.isdisjoint(set(self.request.query_params.get('ordering', '').split(','))):
            query = query.annotate(participants_count=Count('participants'))
        return query

    @action(detail=True, methods=['POST'])
    def add_participants(self, request, pk):
        
        event = self.get_object()
        iduser_id = request.data.get('iduser', None)

        if not iduser_id:
            raise ValidationError("'iduser' field is required for this method")
        
        if not re.fullmatch(CONTROL_NUMBER_PATTERN, iduser_id):
            raise ValidationError("invalid ID format")
        
        iduser = event.participants.filter(pk=iduser_id).first()

        if iduser:
            raise ValidationError("the iduser is already in the list of participants.")

        iduser = IDUser.objects.filter(pk=iduser_id).first()

        if not iduser:
            raise ValidationError("iduser does not exists")

        EventParticipant.objects.create(
            event=event,
            iduser=iduser,
        )

        return Response(status=200)

class EventParticipantViewsets (
        mixins.RetrieveModelMixin,
        mixins.ListModelMixin, 
        viewsets.GenericViewSet,
    ):
    serializer_class = EventParticipantSerializer
    lookup_field = 'iduser'

    filter_backends = (
        filters.OrderingFilter,
        filters.SearchFilter,
    )
    ordering_fields = (
        'iduser__personal_info__id',
        'date_joined',
        'iduser__personal_info__last_name',
    )
    search_fields = (
        'iduser__id',
        'iduser__control_number',
        'iduser__personal_info__first_name',
        'iduser__personal_info__middle_name',
        'iduser__personal_info__last_name',
    )

    def get_event(self):
        event_pk = self.kwargs.get('event_pk')

        try:
            uuid.UUID(event_pk)
        except ValueError:
            raise Http404

        event = get_object_or_404(Event, pk=event_pk)
        return event

    def get_queryset(self):
        return EventParticipant.objects.filter(event=self.get_event())

class EventDetailViewsets (
        mixins.CreateModelMixin,
        viewsets.GenericViewSet,
    ):
    serializer_class = EventDetailSerializer

    def get_event(self):
        event_pk = self.kwargs.get('event_pk')

        event = get_object_or_404(Event, pk=event_pk)
        return event    

    def get_queryset(self):
        return EventDetail.objects.filter(event=self.get_event())

    def perform_create(self, serializer):
        event = self.get_event()
        serializer.save(event=event)

class IDUserViewsets (viewsets.ModelViewSet):
    queryset = IDUser.objects.all()
    serializer_class = IDUserSerializer

    lookup_value_regex = CONTROL_NUMBER_PATTERN

    filter_backends = (
        filters.OrderingFilter,
        filters.SearchFilter,
    )
    ordering_fields = (
        'id',
        'register_date',
        'personal_info__last_name',
    )
    search_fields = (
        'control_number',
        'personal_info__last_name',
        'personal_info__middle_name',
        'personal_info__first_name',
        'personal_info__sss_number',
        'personal_info__tin_number',
        'personal_info__philhealth_number',
    )
    permission_classes = (
        permissions.IsAuthenticated,
    )
    
    @action(detail=True, methods=['GET'])
    def getidfront(self, request, pk, *args, **kwargs):
        id_user = get_object_or_404(IDUser, pk=pk)
        
        fn = f"{id_user.personal_info.first_name} {id_user.personal_info.middle_name} {id_user.personal_info.last_name}"

        id_user_data = IDUserSerializer(id_user).data

        if re.match(r'^http.+', id_user_data.get('personal_info').get('photo')):
            photo_img = Image.open(requests.get(id_user_data.get('personal_info').get('photo'), stream=True).raw)
            sig_img = Image.open(requests.get(id_user_data.get('personal_info').get('signature'), stream=True).raw)
        else:
            photo_img = Image.open(id_user.personal_info.photo.path)
            sig_img = Image.open(id_user.personal_info.signature.path)

        fe_ph_id = FraternalEaglePHID(
            photo=photo_img,
            signature=sig_img,
            full_name=fn,
            control_no=id_user_data.get('id'),
            position=id_user_data.get('personal_info').get('designation'),
            circle=id_user_data.get('personal_info').get('circle_name'),
            legion=id_user_data.get('personal_info').get('legion'),
        )

        imf = fe_ph_id.make_front()

        if not request.user.is_superuser:
            logo = Image.open(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/logo.png'))
            logo.thumbnail((192, 192))
            imf = add_watermark(imf, logo, 0.2)

        imf = imf.convert('RGB')
        byte_data = image_to_byte_io(imf, format='jpeg')

        filename = f"{id_user.id}-ID-front.jpeg"
        resp = FileResponse(byte_data, filename=filename)
        resp.set_headers({
            'Content-Type': 'image/jpeg',
            'Content-Disposition': f"inline; filename=\"{filename}\"",
        })

        return resp

    @action(detail=True, methods=['GET'])
    def getidback(self, request, *args, **Kwargs):
        id_user = self.get_object()
        
        fn = f"{id_user.personal_info.first_name} {id_user.personal_info.middle_name} {id_user.personal_info.last_name}"

        id_user_data = IDUserSerializer(id_user).data

        qr = generate_qr_for_user(fn, id_user.personal_info.contact_number, id_user.personal_info.photo.url, str(id_user.id))

        fe_ph_id = FraternalEaglePHID(
            address=id_user_data.get('personal_info').get('address'),
            date_of_birth=id_user_data.get('personal_info').get('birth_date'),
            mobile_no=id_user_data.get('personal_info').get('contact_number'),
            sss_no=id_user_data.get('personal_info').get('sss_number'),
            tin=id_user_data.get('personal_info').get('tin_number'),
            philhealth=id_user_data.get('personal_info').get('philhealth_number'),
            blood_type=id_user_data.get('personal_info').get('blood_type'),
            contact_person=id_user_data.get('emergency_info').get('contact_person'),
            contact_number=id_user_data.get('emergency_info').get('contact_person_number'),
            contact_address=id_user_data.get('emergency_info').get('contact_person_address'),
            qr=qr, # Image
        )

        imb = fe_ph_id.make_back()


        if not request.user.is_superuser:
            logo = Image.open(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/logo.png'))
            logo.thumbnail((192, 192))
            imb = add_watermark(imb, logo, 0.2)

        imb = imb.convert('RGB')
        byte_data = image_to_byte_io(imb, format='jpeg')

        filename = f"{id_user.id}-ID-back.jpeg"
        resp = FileResponse(byte_data, filename=filename)
        resp.set_headers({
            'Content-Type': 'image/jpeg',
            'Content-Disposition': f"inline; filename=\"{filename}\"",
        })

        return resp

    @action(detail=True, methods=['GET'])
    def getid(self, request, pk, *args, **kwargs):

        id_user = get_object_or_404(IDUser, pk=pk)
        
        fn = f"{id_user.personal_info.first_name} {id_user.personal_info.middle_name} {id_user.personal_info.last_name}"

        id_user_data = IDUserSerializer(id_user).data

        qr = generate_qr_for_user(fn, id_user.personal_info.contact_number, id_user.personal_info.photo.url, str(id_user.id))

        if re.match(r'^http.+', id_user_data.get('personal_info').get('photo')):
            photo_img = Image.open(requests.get(id_user_data.get('personal_info').get('photo'), stream=True).raw)
            sig_img = Image.open(requests.get(id_user_data.get('personal_info').get('signature'), stream=True).raw)
        else:
            photo_img = Image.open(id_user.personal_info.photo.path)
            sig_img = Image.open(id_user.personal_info.signature.path)

        fe_ph_id = FraternalEaglePHID(
            photo=photo_img,
            signature=sig_img,
            full_name=fn,
            control_no=id_user_data.get('id'),
            position=id_user_data.get('personal_info').get('designation'),
            circle=id_user_data.get('personal_info').get('circle_name'),
            legion=id_user_data.get('personal_info').get('legion'),
            address=id_user_data.get('personal_info').get('address'),
            date_of_birth=id_user_data.get('personal_info').get('birth_date'),
            mobile_no=id_user_data.get('personal_info').get('contact_number'),
            sss_no=id_user_data.get('personal_info').get('sss_number'),
            tin=id_user_data.get('personal_info').get('tin_number'),
            philhealth=id_user_data.get('personal_info').get('philhealth_number'),
            blood_type=id_user_data.get('personal_info').get('blood_type'),
            contact_person=id_user_data.get('emergency_info').get('contact_person'),
            contact_number=id_user_data.get('emergency_info').get('contact_person_number'),
            contact_address=id_user_data.get('emergency_info').get('contact_person_address'),
            qr=qr, # Image
        )

        imf = fe_ph_id.make_front()
        imb = fe_ph_id.make_back()
        imb_w, imb_h = imb.size


        logo = Image.open(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/logo.png'))
        logo.thumbnail((192, 192))

        margin = 50
        space_x = 25
        cont = Image.new('RGBA', (imb_w + imb_w + margin + space_x, imb_h + margin), color=(255, 255, 255, 255))
        cont.paste(imf, (int(margin / 2), int(margin / 2)))
        cont.paste(imb, (imb_w + int(margin / 2) + space_x, int(margin / 2)))

        if not request.user.is_superuser:
            cont = add_watermark(cont, logo, 0.2)

        cont = cont.convert('RGB')
        byte_data = image_to_byte_io(cont, format='jpeg')

        filename = f"{id_user.id}.jpeg"
        resp = FileResponse(byte_data, filename=filename)
        resp.set_headers({
            'Content-Type': 'image/jpeg',
            'Content-Disposition': f"inline; filename=\"{filename}\"",
        })

        return resp

    def get_permissions(self):
        action = self.action
        if action == 'create' or action == 'retrieve':
            return [permissions.AllowAny()]
            
        return super(IDUserViewsets, self).get_permissions()
    
    def get_queryset(self):
        # prevent api user from getting IDUser with empty personal and emergency info
        return super(IDUserViewsets, self).get_queryset().filter(personal_info__isnull=False, emergency_info__isnull=False)

def admin_redirect_to_main_page_view(request):
    response = redirect('/admin/userlists/')
    return response

from .utils import get_dashboard

@api_view(['GET'])
def id_user_dashboard_view(request):
    data = get_dashboard()
    return Response(status=200, data=data)