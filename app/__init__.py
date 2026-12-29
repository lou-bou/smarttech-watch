from datetime import timezone

from flask import Flask, render_template
from flask_login import LoginManager, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(connection, _record):
    """Permet de consulter le site pendant qu'une collecte écrit dans la base."""
    if connection.__class__.__module__.startswith("sqlite3"):
        cursor = connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)

    if app.config["BEHIND_PROXY"]:  # l'adresse du visiteur est transmise par le proxy
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Connectez-vous pour accéder à cette page."
    login_manager.login_message_category = "warning"

    from app import models

    @login_manager.user_loader
    def load_user(user_id):
        user = db.session.get(models.User, int(user_id))
        return user if user and user.is_active else None  # un compte désactivé perd sa session

    from app.routes.alerts import alerts
    from app.routes.analysis import analysis
    from app.routes.articles import articles
    from app.routes.auth import auth
    from app.routes.main import main
    from app.routes.needs import count_waiting, needs
    from app.routes.reports import reports
    from app.routes.sources import sources
    from app.routes.themes import themes
    from app.routes.users import users

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(articles, url_prefix="/articles")
    app.register_blueprint(sources, url_prefix="/sources")
    app.register_blueprint(analysis, url_prefix="/analysis")
    app.register_blueprint(themes, url_prefix="/themes")
    app.register_blueprint(reports, url_prefix="/reports")
    app.register_blueprint(alerts, url_prefix="/alerts")
    app.register_blueprint(needs, url_prefix="/needs")
    app.register_blueprint(users, url_prefix="/users")

    with app.app_context():
        from app.schema import upgrade_schema
        upgrade_schema()

    from app.cli import register_cli
    register_cli(app)

    @app.context_processor
    def inject_globals():
        unread = open_needs = 0
        if current_user and current_user.is_authenticated:  # None hors requête (collecte)
            unread = models.Alert.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
            open_needs = count_waiting(current_user)
        return {"unread_alerts": unread, "open_needs": open_needs, "ROLE_LABELS": models.ROLE_LABELS}

    from app.services.analytics import chart_axis
    app.add_template_filter(chart_axis)

    @app.template_filter("nb")
    def nb(value):
        """Sépare les milliers par une espace insécable : 2 235."""
        return f"{value:,}".replace(",", "\u00a0")

    @app.template_filter("date_fr")
    def date_fr(value, fmt="%d/%m/%Y"):
        return value.strftime(fmt) if value else "Non précisée"

    @app.template_filter("local")
    def local(value, fmt="%d/%m/%Y à %H:%M"):
        """Les dates sont stockées en UTC ; l'affichage suit l'heure de la machine."""
        return value.replace(tzinfo=timezone.utc).astimezone().strftime(fmt) if value else "Jamais"

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Robots-Tag"] = "noindex"
        return response

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, title="Accès refusé",
                               message="Votre rôle ne permet pas d'accéder à cette fonctionnalité."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, title="Page introuvable",
                               message="Cette page n'existe pas ou n'est plus disponible."), 404

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return render_template("error.html", code=400, title="Formulaire expiré",
                               message="Rechargez la page puis recommencez."), 400

    if app.config["SCHEDULER_ENABLED"]:
        from app.services.jobs import start_scheduler
        start_scheduler(app)

    return app
