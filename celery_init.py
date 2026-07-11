from celery import Celery, Task


def celery_init_app(app):
    """
    Wraps every Celery task so it runs inside the Flask app's context —
    without this, a task's db.session queries would fail, since
    SQLAlchemy needs an active app context to know which app/database
    it's talking to. This is the same pattern used across all the
    reference MAD-II projects (it's effectively the standard way to
    combine Flask + Celery).
    """
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(app.name, task_cls=FlaskTask)
    celery_app.config_from_object('celery_config')
    celery_app.set_default()
    app.extensions['celery'] = celery_app
    return celery_app