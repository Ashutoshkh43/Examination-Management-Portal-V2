from celery import Celery, Task
from app import app
from celery.schedules import crontab

class FlaskContextTask(Task):
    abstract = True

    def __call__(self, *args, **kwargs):
        with app.app_context():
            return self.run(*args, **kwargs)


celery = Celery(
    'emp',
    task_cls=FlaskContextTask,
    include=[
    'tasks.test_task',
    'tasks.email_tasks',
    'tasks.reminders',
    'tasks.report_tasks',
    'tasks.export_tasks'
    ]
)

celery.conf.update(
    broker_url=app.config['CELERY_BROKER_URL'],
    result_backend=app.config['CELERY_RESULT_BACKEND'],
    timezone=app.config['CELERY_TIMEZONE'],
    enable_utc=app.config['CELERY_ENABLE_UTC'],
    task_track_started=True,
    result_expires=3600
)
celery.conf.beat_schedule = {
    'daily-student-exam-reminders': {
        'task': 'tasks.reminders.send_exam_reminders',
        'schedule': crontab(
            hour=8,
            minute=0
        )
    }
}