import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")


def _secret_key():
    """Clé de session : variable d'environnement, sinon clé locale générée une fois."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = os.path.join(BASE_DIR, "instance", "secret_key")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


class Config:
    SECRET_KEY = _secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(DATA_DIR, "smarttech.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_NAME = "veille_session"
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_HTTPONLY = True

    # Site en ligne derrière un proxy HTTPS (par exemple un tunnel Cloudflare)
    BEHIND_PROXY = os.environ.get("BEHIND_PROXY") == "1"
    SESSION_COOKIE_SECURE = BEHIND_PROXY
    NOTICE = os.environ.get("NOTICE")  # bandeau affiché en haut des pages

    # Un article dont le score de pertinence est sous ce seuil est masqué (hors sujet)
    RELEVANCE_THRESHOLD = 0.40

    # Collecte automatique, à chaque heure pleine. Chaque source garde son propre délai de lecture
    SCHEDULER_ENABLED = os.environ.get("SCHEDULER", "1") == "1"
    COLLECT_EVERY = min(24, max(1, int(os.environ.get("COLLECT_EVERY", "1"))))  # en heures
    COLLECT_IN_BACKGROUND = True

    # Diffusion par e-mail. Sans SMTP_HOST, les messages sont écrits dans data/outbox
    SMTP_HOST = os.environ.get("SMTP_HOST")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
    MAIL_FROM = os.environ.get("MAIL_FROM", "veille@smarttech.example")
    OUTBOX_DIR = os.path.join(DATA_DIR, "outbox")


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SCHEDULER_ENABLED = False
    COLLECT_IN_BACKGROUND = False
    SMTP_HOST = None
