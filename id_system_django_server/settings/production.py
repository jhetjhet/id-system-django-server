from .defaults import *
import django_heroku
import environ

# init environment variable
env = environ.Env()
environ.Env.read_env()

DEBUG = False

# AWS S3 CONFIGS
# django-storages configs
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'

AWS_ACCESS_KEY_ID = env('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = env('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = env('AWS_STORAGE_BUCKET_NAME')


# Activate Django-Heroku.
django_heroku.settings(locals())