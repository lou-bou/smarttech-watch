
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db


# 1. Utilisateurs
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# 2. Thèmes de veille
class Theme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text)

    keywords = db.relationship(
        "Keyword", backref="theme", cascade="all, delete-orphan"
    )

    articles = db.relationship("Article", backref="theme")


# 3. Mots-clés
class Keyword(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=False)


# 4. Sources d'information
class Source(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    url = db.Column(db.String(500), unique=True, nullable=False)
    source_type = db.Column(db.String(50), nullable=False)  # RSS ou Website
    is_active = db.Column(db.Boolean, default=True)
    last_checked = db.Column(db.DateTime)

    articles = db.relationship("Article", backref="source")


# 5. Articles collectés
class Article(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    content = db.Column(db.Text)
    url = db.Column(db.String(1000), unique=True, nullable=False)
    published_at = db.Column(db.DateTime)
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    summary = db.Column(db.Text)
    status = db.Column(db.String(50), default="pending")

    source_id = db.Column(db.Integer, db.ForeignKey("source.id"), nullable=False)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=True)
