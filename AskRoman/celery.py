import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'AskRoman.settings')

app = Celery('AskRoman')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
