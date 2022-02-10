from datetime import date
from rest_framework import viewsets, filters
from .models import IDUser
from .serializers import IDUserSerializer
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, redirect
from django.conf import settings
from pathlib import Path

from django.http import FileResponse, response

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

class IDUserViewsets (viewsets.ModelViewSet):
    queryset = IDUser.objects.all()
    serializer_class = IDUserSerializer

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
    def getid(self, request, pk, *args, **kwargs):

        id_user = get_object_or_404(IDUser, pk=pk)

        fn = f"{id_user.personal_info.first_name} {id_user.personal_info.middle_name} {id_user.personal_info.last_name}"

        id_user_data = IDUserSerializer(id_user).data

        qr = generate_qr_for_user(fn, id_user.personal_info.contact_number, id_user.personal_info.photo.url, id_user.personal_info.signature.url)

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
            control_no='123456789',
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

        # return Response()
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