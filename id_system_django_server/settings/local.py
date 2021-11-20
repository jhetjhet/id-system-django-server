from .defaults import *

ALLOWED_HOSTS = ['*']

# MEDIA FILES CONFIG
MEDIA_ROOT = Path.joinpath(BASE_DIR, 'media')
MEDIA_URL = '/media/'