from django.db import models
from uuid import uuid4
from os.path import splitext
from django.utils import timezone
from shortuuid import ShortUUID

CONTROL_NUMBER_ALPHABETS = '0123456789'
CONTROL_NUMBER_PATTERN = r'FEO(?P<year>\d{2})-(?P<numset1>\d{4})-(?P<numset2>\d{4})'
CONTROL_NUMBER_LENGTH = 15
CONTROL_NUMBER_ID_LENGTH = 8
def generate_control_number():
    time_now = timezone.now()
    num_id = ShortUUID(alphabet=CONTROL_NUMBER_ALPHABETS).random(length=CONTROL_NUMBER_ID_LENGTH)
    return f'FEO{str(time_now.year)[2:]}-{num_id[:4]}-{num_id[4:]}'


class Event(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    date_start = models.DateTimeField(auto_now_add=True)
    date_end = models.DateTimeField(default=None, null=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField()
    participants = models.ManyToManyField('IDUser', through='EventParticipant', through_fields=('event', 'iduser'))

class EventParticipant(models.Model):
    event = models.ForeignKey('Event', on_delete=models.CASCADE)
    iduser = models.ForeignKey('IDUser', on_delete=models.CASCADE, related_name='participated_events')
    date_joined = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['event', 'iduser'], name='participants-unique-event-iduser'),
        ]

class EventDetail(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    event = models.ForeignKey('Event', on_delete=models.CASCADE, related_name='additional_details')
    title = models.CharField(max_length=255)
    

class IDUser (models.Model):
    id = models.CharField(max_length=CONTROL_NUMBER_LENGTH, primary_key=True, default=generate_control_number, editable=False)
    register_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.control_number

def id_photo_save_loc(instance, filename):
    _, ext = splitext(filename)
    return 'media/{0}/photos/id{1}'.format(f'{instance.iduser.id}', ext)
def sig_photo_save_loc(instance, filename):
    _, ext = splitext(filename)
    return 'media/{0}/photos/signature{1}'.format(f'{instance.iduser.id}', ext)
class PersonalInformation (models.Model):

    iduser = models.OneToOneField(IDUser, on_delete=models.CASCADE, related_name='personal_info')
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
    iduser = models.OneToOneField(IDUser, on_delete=models.CASCADE, related_name='emergency_info')
    contact_person = models.CharField(max_length=255)
    contact_person_number = models.CharField(max_length=11)
    contact_person_address = models.TextField()

    def __str__(self):
        return f"{self.iduser.personal_info.last_name}, {self.iduser.personal_info.first_name}"