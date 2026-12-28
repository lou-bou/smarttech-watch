"""Exécution en arrière-plan : bouton de collecte et planification horaire."""
import threading

from apscheduler.schedulers.background import BackgroundScheduler

from app import db
from app.models import CollectionRun, now
from app.services.pipeline import run_collection

_lock = threading.Lock()


def is_running():
    return _lock.locked()


def _work(app, run_id):
    try:
        with app.app_context():
            run_collection(run_id=run_id)
    finally:
        _lock.release()


def start_collection(app, trigger="manuel"):
    """Lance une collecte ; retourne False si une autre est déjà en cours."""
    if not _lock.acquire(blocking=False):
        return False
    try:
        with app.app_context():
            run = CollectionRun(trigger=trigger)
            db.session.add(run)
            db.session.commit()
            run_id = run.id
        if app.config["COLLECT_IN_BACKGROUND"]:
            threading.Thread(target=_work, args=(app, run_id), daemon=True).start()
        else:
            _work(app, run_id)
    except Exception:
        if _lock.locked():
            _lock.release()
        raise
    return True


def start_scheduler(app):
    with app.app_context():  # collectes coupées par un arrêt du serveur
        for run in CollectionRun.query.filter_by(finished_at=None):
            run.finished_at, run.errors = now(), ["Collecte interrompue par un arrêt de l'application"]
        db.session.commit()
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(start_collection, "cron", hour=f"*/{app.config['COLLECT_EVERY']}", minute=0,
                      args=[app, "planifié"], misfire_grace_time=3600, coalesce=True)
    scheduler.start()
    app.extensions["scheduler"] = scheduler
