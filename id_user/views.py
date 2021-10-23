from rest_framework import viewsets
from .models import IDUser
from .serializers import IDUserSerializer

class IDUserViewsets (viewsets.ModelViewSet):
    queryset = IDUser.objects.all()
    serializer_class = IDUserSerializer