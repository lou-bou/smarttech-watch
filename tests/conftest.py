import os
import sys

import pytest
from flask import g
from flask.testing import FlaskClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db  # noqa: E402
from app.cli import USERS, seed  # noqa: E402
from app.routes.auth import _failures  # noqa: E402
from app.models import Article, Source, now  # noqa: E402
from app.services.text import title_key  # noqa: E402
from config import TestConfig  # noqa: E402


class Client(FlaskClient):
    """Les tests gardent un contexte ouvert, où Flask-Login mémorise l'utilisateur.
    On l'oublie avant chaque requête, comme en fonctionnement réel."""
    def open(self, *args, **kwargs):
        g.pop("_login_user", None)
        return super().open(*args, **kwargs)


@pytest.fixture
def app(tmp_path):
    class Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"
        OUTBOX_DIR = str(tmp_path / "outbox")

    _failures.clear()
    app = create_app(Config)
    app.test_client_class = Client
    with app.app_context():
        seed()
        yield app
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def login(app):
    passwords = {name: password for name, _, password, _ in USERS}

    def _login(username):
        client = app.test_client()
        response = client.post("/login", data={"username": username, "password": passwords[username]})
        assert response.status_code == 302
        return client
    return _login


@pytest.fixture
def make_article(app):
    def _make(title="Synthetic data generation for tabular records", **values):
        values.setdefault("url", f"https://example.com/{title_key(title).replace(' ', '-')}")
        values.setdefault("published_at", now())
        values.setdefault("is_relevant", True)
        article = Article(title=title, title_key=title_key(title),
                          source_id=Source.query.first().id, **values)
        db.session.add(article)
        db.session.commit()
        return article
    return _make
