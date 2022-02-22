from dataclasses import fields
from tkinter.tix import Tree
from django.db import models
from rest_framework import serializers
from .models import (
    Event,
    EventDetail,
    EventDetailData,
    EventParticipant,
    IDUser,
    PersonalInformation,
    EmergencyInformation,
)
from rest_framework.utils import model_meta

def get_changed_fields(instance, validated_data, changed_data=[]):
    for field, value in validated_data.items():
        if not isinstance(value, dict):
            if value != getattr(instance, field, None):
                changed_data.append(field)
        else:
            get_changed_fields(getattr(instance, field), validated_data[field], changed_data)
    return changed_data

class UpdateFieldsModelSerializer(serializers.ModelSerializer):
    
    def update(self, instance, validated_data):
        info = model_meta.get_field_info(instance)

        update_fields = get_changed_fields(instance, validated_data, changed_data=[])

        m2m_fields = []
        for attr, value in validated_data.items():
            if attr in info.relations and info.relations[attr].to_many:
                m2m_fields.append((attr, value))
            else:
                setattr(instance, attr, value)

        instance.save(update_fields=update_fields)

        for attr, value in m2m_fields:
            field = getattr(instance, attr)
            field.set(value)

        return instance

class PersonalInformationSerializer (UpdateFieldsModelSerializer):

    class Meta:
        model = PersonalInformation
        fields = (
            'photo',
            'signature',
            'first_name',
            'last_name',
            'middle_name',
            'address',
            'birth_date',
            'contact_number',

            'blood_type',
            'circle_name',
            'legion',
            'designation',
            'sss_number',
            'tin_number',
            'philhealth_number',
        )

class EmergencyInformationSerializer (UpdateFieldsModelSerializer):

    class Meta:
        model = EmergencyInformation
        fields = (
            'contact_person',
            'contact_person_number',
            'contact_person_address',
        )

class IDUserSerializer (serializers.ModelSerializer):
    personal_info = PersonalInformationSerializer(many=False)
    emergency_info = EmergencyInformationSerializer(many=False)

    class Meta:
        model = IDUser
        fields = (
            'id',
            'control_number',
            'register_date',
            'personal_info',
            'emergency_info',
        )
    
    def create(self, validated_data):
        personal_info_data = validated_data.pop('personal_info')
        emergency_info_data = validated_data.pop('emergency_info')

        iduser = IDUser.objects.create(**validated_data)

        if personal_info_data:
            PersonalInformation.objects.create(iduser=iduser, **personal_info_data)

        if emergency_info_data:
            EmergencyInformation.objects.create(iduser=iduser, **emergency_info_data)

        return iduser
    
    def update(self, instance, validated_data):
        personal_info_data = validated_data.pop('personal_info')
        emergency_info_data = validated_data.pop('emergency_info')


        if personal_info_data:
            personal_info_ser = PersonalInformationSerializer(instance.personal_info, data={**personal_info_data}, partial=True)
            personal_info_ser.is_valid(raise_exception=True)
            personal_info_ser.save()

        if emergency_info_data:
            emergency_info_ser = EmergencyInformationSerializer(instance.emergency_info, data={**emergency_info_data}, partial=True)
            emergency_info_ser.is_valid(raise_exception=True)
            emergency_info_ser.save()

        instance.refresh_from_db()

        return instance

class EventDetailDataSerializer(serializers.ModelSerializer):

    class Meta:
        model = EventDetailData
        fields = (
            'id',
            'name',
            'value',
        )

class EventDetailSerializer(serializers.ModelSerializer):
    datas = EventDetailDataSerializer(many=True)

    class Meta:
        model = EventDetail
        fields = (
            'id',
            'title',
            'datas',
        )

    def create(self, validated_data):
        datas = validated_data.pop('datas', [])

        event_detail = EventDetail.objects.create(**validated_data)

        for data in datas:
            EventDetailData.objects.create(event_detail=event_detail, **data)

        return event_detail

class EventParticipantSerializer(serializers.ModelSerializer):
    iduser = serializers.SerializerMethodField()

    class Meta:
        model = EventParticipant
        fields = (
            'iduser',
            'date_joined',
        )

    def get_iduser(self, obj):
        return {
            'id': obj.iduser.id,
            'first_name': obj.iduser.personal_info.first_name,
            'middle_name': obj.iduser.personal_info.middle_name,
            'last_name': obj.iduser.personal_info.last_name,
        }

class EventSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    additional_details = EventDetailSerializer(many=True, allow_null=True, write_only=True, required=False)
    additional_details_id = serializers.PrimaryKeyRelatedField(many=True, read_only=True, source='additional_details')

    class Meta:
        model = Event
        fields = (
            'id',
            'date_start',
            'date_end',
            'title',
            'description',
            'participants',
            'additional_details',
            'additional_details_id',
        )
        extra_kwargs = {
            'date_end': {
                'read_only': True,
            },
        }

    def create(self, validated_data):
        additional_details = validated_data.pop('additional_details')
        event = Event.objects.create(**validated_data)

        for detail in additional_details:
            print(detail)
            event_detail_ser = EventDetailSerializer(data={**detail})
            event_detail_ser.is_valid(raise_exception=True)
            event_detail_ser.save(event=event)

        return event

    def get_participants(self, obj):
        return obj.participants.all().count()