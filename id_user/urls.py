from rest_framework import routers, urlpatterns
from .views import IDUserViewsets

router = routers.SimpleRouter()

router.register('iduser', IDUserViewsets)

urlpatterns = router.urls