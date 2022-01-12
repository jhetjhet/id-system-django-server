from django.db import models
from uuid import uuid4
from os.path import splitext
from django.utils import timezone
from shortuuid import ShortUUID

CONTROL_NUMBER_ALPHABETS = '0123456789'
CONTROL_NUMBER_LENGTH = 8
def generate_control_number():
    time_now = timezone.now()
    num_id = ShortUUID(alphabet=CONTROL_NUMBER_ALPHABETS).random(length=CONTROL_NUMBER_LENGTH)
    return f'FEO{str(time_now.year)[2:]}-{num_id[:4]}-{num_id[4:]}'

class IDUser (models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    control_number = models.CharField(max_length=(CONTROL_NUMBER_LENGTH + 4), default=generate_control_number)
    register_date = models.DateTimeField(auto_now_add=True)
    personal_info = models.OneToOneField('PersonalInformation', on_delete=models.CASCADE)
    emergency_info = models.OneToOneField('EmergencyInformation', on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.personal_info.last_name}, {self.personal_info.first_name}"

def id_photo_save_loc(instance, filename):
    _, ext = splitext(filename)
    return 'media/{0}/photos/id{1}'.format(f'{instance.folder_name}', ext)
def sig_photo_save_loc(instance, filename):
    _, ext = splitext(filename)
    return 'media/{0}/photos/signature{1}'.format(f'{instance.folder_name}', ext)
class PersonalInformation (models.Model):

    def __init__(self, *args, **kwargs):
        self.folder_name = uuid4()
        super().__init__(*args, **kwargs)

    photo = models.ImageField(upload_to=id_photo_save_loc)
    signature = models.ImageField(upload_to=sig_photo_save_loc)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    middle_name = models.CharField(max_length=255)
    address = models.TextField()
    birth_date = models.DateField()
    contact_number = models.CharField(max_length=11)

    blood_type = models.CharField(max_length=5, blank=True, null=True)
    circle_name = models.CharField(max_length=255)
    legion = models.CharField(max_length=255)
    designation = models.CharField(max_length=255)
    sss_number = models.CharField(max_length=255, blank=True, null=True)
    tin_number = models.CharField(max_length=255, blank=True, null=True)
    philhealth_number = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.last_name}, {self.first_name}"


class EmergencyInformation (models.Model):
    contact_person = models.CharField(max_length=255)
    contact_person_number = models.CharField(max_length=11)
    contact_person_address = models.TextField()

    def __str__(self):
        return f"{self.iduser.personal_info.last_name}, {self.iduser.personal_info.first_name}"