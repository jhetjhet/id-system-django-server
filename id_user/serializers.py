from django.db import models
from rest_framework import serializers
from .models import (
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
        