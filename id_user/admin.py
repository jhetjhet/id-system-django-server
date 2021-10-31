from django.contrib import admin
from .models import (
    IDUser,
    PersonalInformation,
    EmergencyInformation,
)

admin.site.register(IDUser)
admin.site.register(PersonalInformation)
admin.site.register(EmergencyInformation)