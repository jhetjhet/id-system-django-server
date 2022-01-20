from django.db import models
from rest_framework import serializers
from .models import (
    IDUser,
    PersonalInformation,
    EmergencyInformation,
)

class PersonalInformationSerializer (serializers.ModelSerializer):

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

class EmergencyInformationSerializer (serializers.ModelSerializer):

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

        if personal_info_data:
            personal_info = PersonalInformation.objects.create(**personal_info_data)

        if emergency_info_data:
            emergency_info = EmergencyInformation.objects.create(**emergency_info_data)

        iduser = IDUser.objects.create(personal_info=personal_info, emergency_info=emergency_info, **validated_data)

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
        