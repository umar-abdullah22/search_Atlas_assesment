import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'library_system.settings')

app = Celery('library_system')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.conf.beat_scheule={
    'check_overdue_loans': {
        'task': 'library.tasks.check_overdue_loans',
        'schedule': crontab(hour=12, minute=0) # runs 12 am daily
    }
}
app.autodiscover_tasks()

