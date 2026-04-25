"""
Celery Async Task Queue
- Background job processing
- Retry mechanisms
- Task tracking
"""

import os
from celery import Celery, Task
from celery.result import AsyncResult
from kombu import Exchange, Queue
import json
from datetime import datetime, timedelta

# Celery configuration
CELERY_BROKER = os.environ.get('CELERY_BROKER', 'redis://localhost:6379/0')
CELERY_BACKEND = os.environ.get('CELERY_BACKEND', 'redis://localhost:6379/1')

app = Celery('geo_platform')
app.conf.update(
    broker_url=CELERY_BROKER,
    result_backend=CELERY_BACKEND,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes hard limit
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=3600,  # Results expire after 1 hour
    task_default_retry_delay=60,
    task_max_retries=3,
)

# Define queues
app.conf.task_queues = (
    Queue('default', Exchange('default'), routing_key='default'),
    Queue('crawl', Exchange('crawl'), routing_key='crawl'),
    Queue('analysis', Exchange('analysis'), routing_key='analysis'),
    Queue('content', Exchange('content'), routing_key='content'),
    Queue('reports', Exchange('reports'), routing_key='reports'),
    Queue('notifications', Exchange('notifications'), routing_key='notifications'),
)

app.conf.task_routes = {
    'server.tasks.crawl_website': {'queue': 'crawl'},
    'server.tasks.analyze_content': {'queue': 'analysis'},
    'server.tasks.generate_content': {'queue': 'content'},
    'server.tasks.generate_report': {'queue': 'reports'},
    'server.tasks.send_notification': {'queue': 'notifications'},
}

class CallbackTask(Task):
    """Task with callbacks"""
    def on_success(self, retval, task_id, args, kwargs):
        """Success callback"""
        print(f'Task {task_id} succeeded: {retval}')
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Retry callback"""
        print(f'Task {task_id} retrying: {exc}')
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Failure callback"""
        print(f'Task {task_id} failed: {exc}')

app.Task = CallbackTask

# Task definitions
@app.task(bind=True, max_retries=3)
def crawl_website(self, url: str, org_name: str, org_url: str, max_pages: int = 3):
    """Crawl website in background"""
    try:
        from src.main import run_pipeline
        from pathlib import Path
        import datetime as dt
        
        ts = dt.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
        output_dir = Path(os.environ.get('OUTPUT_DIR', './output')) / f"run-{ts}"
        
        result = run_pipeline(url, org_name, org_url, max_pages=max_pages, output_dir=output_dir)
        return {'ok': True, 'result': result, 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def analyze_content(self, job_id: int, api_keys: dict = None):
    """Analyze content in background"""
    try:
        from server import ai_analysis, job_queue
        
        job = job_queue.get_job(job_id)
        if not job:
            return {'ok': False, 'error': 'Job not found'}
        
        result_path = job.get('result_path')
        if not result_path:
            return {'ok': False, 'error': 'No results yet'}
        
        from pathlib import Path
        audit_path = Path(result_path) / 'audit.json'
        
        with open(audit_path, 'r', encoding='utf-8') as f:
            audit = json.load(f)
        
        pages = audit.get('pages', [])
        analysis = ai_analysis.analyze_pages(pages, api_keys=api_keys or {})
        
        return {'ok': True, 'analysis': analysis, 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def generate_content(self, keyword: str, lang: str = 'en', api_keys: dict = None):
    """Generate content in background"""
    try:
        from server import content_engine
        
        result = content_engine.generate_article(
            keyword, lang=lang, api_keys=api_keys or {}
        )
        return {'ok': True, 'result': result, 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def generate_report(self, job_id: int, format: str = 'html'):
    """Generate report in background"""
    try:
        from server import reports, job_queue
        
        job = job_queue.get_job(job_id)
        if not job:
            return {'ok': False, 'error': 'Job not found'}
        
        result_path = job.get('result_path')
        if not result_path:
            return {'ok': False, 'error': 'No results yet'}
        
        if format == 'html':
            html = reports.build_html_report(result_path)
            return {'ok': True, 'report': html, 'format': 'html', 'task_id': self.request.id}
        elif format == 'pdf':
            from pathlib import Path
            out_pdf = Path(result_path) / f'report-{job_id}.pdf'
            html = reports.build_html_report(result_path)
            ok = reports.try_render_pdf(html, out_pdf)
            return {'ok': ok, 'path': str(out_pdf) if ok else None, 'format': 'pdf', 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def send_notification(self, user_id: int, notification_type: str, data: dict):
    """Send notification in background"""
    try:
        from server import notifications
        
        result = notifications.send_notification(user_id, notification_type, data)
        return {'ok': True, 'result': result, 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def send_email_report(self, to_email: str, subject: str, html: str):
    """Send email report in background"""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        smtp_host = os.environ.get('SMTP_HOST')
        smtp_user = os.environ.get('SMTP_USER')
        smtp_pass = os.environ.get('SMTP_PASS')
        
        if not all([smtp_host, smtp_user, smtp_pass]):
            return {'ok': False, 'error': 'SMTP not configured'}
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = smtp_user
        msg['To'] = to_email
        
        msg.attach(MIMEText(html, 'html'))
        
        with smtplib.SMTP(smtp_host, 587) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        
        return {'ok': True, 'email': to_email, 'task_id': self.request.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@app.task(bind=True, max_retries=3)
def scheduled_crawl(self, url: str, org_name: str, org_url: str, max_pages: int = 3):
    """Scheduled crawl task"""
    try:
        result = crawl_website.apply_async(
            args=[url, org_name, org_url, max_pages],
            queue='crawl'
        )
        return {'ok': True, 'task_id': result.id}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

# Task management functions
def enqueue_task(task_name: str, *args, queue: str = 'default', **kwargs):
    """Enqueue a task"""
    task = app.send_task(task_name, args=args, kwargs=kwargs, queue=queue)
    return task.id

def get_task_status(task_id: str) -> dict:
    """Get task status"""
    result = AsyncResult(task_id, app=app)
    return {
        'task_id': task_id,
        'status': result.status,
        'result': result.result if result.ready() else None,
        'progress': result.info if isinstance(result.info, dict) else None
    }

def cancel_task(task_id: str):
    """Cancel a task"""
    result = AsyncResult(task_id, app=app)
    result.revoke(terminate=True)
    return {'ok': True, 'task_id': task_id}

def get_active_tasks() -> list:
    """Get active tasks"""
    try:
        from celery.app.control import Inspect
        insp = Inspect(app=app)
        active = insp.active()
        
        tasks = []
        if active:
            for worker, task_list in active.items():
                tasks.extend(task_list)
        
        return tasks
    except Exception as e:
        print(f"Error getting active tasks: {e}")
        return []

def get_scheduled_tasks() -> list:
    """Get scheduled tasks"""
    try:
        from celery.app.control import Inspect
        insp = Inspect(app=app)
        scheduled = insp.scheduled()
        
        tasks = []
        if scheduled:
            for worker, task_list in scheduled.items():
                tasks.extend(task_list)
        
        return tasks
    except Exception as e:
        print(f"Error getting scheduled tasks: {e}")
        return []

def get_worker_stats() -> dict:
    """Get worker statistics"""
    try:
        from celery.app.control import Inspect
        insp = Inspect(app=app)
        stats = insp.stats()
        
        if stats:
            return stats
        return {}
    except Exception as e:
        print(f"Error getting worker stats: {e}")
        return {}

def purge_queue(queue_name: str):
    """Purge a queue"""
    try:
        app.control.purge()
        return {'ok': True, 'queue': queue_name}
    except Exception as e:
        return {'ok': False, 'error': str(e)}
