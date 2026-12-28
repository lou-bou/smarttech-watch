"""Commandes : flask --app run init | collect | classify | import-old"""
import os
import sqlite3
from datetime import datetime

import click

from app import db
from app.models import CRITERIA, AlertRule, Article, Keyword, Source, Theme, User
from app.services import taxonomy
from app.services.text import clean_html, title_key

USERS = [
    ("information", "information@smarttech.example", "Info123!", "professionnel_information"),
    ("specialiste", "specialiste@smarttech.example", "Spec123!", "specialiste_domaine"),
    ("decideur", "decideur@smarttech.example", "Dec123!", "decideur_strategique"),
    ("admin", "admin@smarttech.example", "Admin123!", "administrateur"),
]

RULES = [
    ("specialiste", "Risque de réidentification",
     "re-identification, membership inference, disclosure risk", True),
    ("specialiste", "Nouvelles méthodes d'augmentation", "data augmentation, SMOTE, oversampling", False),
    ("information", "Nouvelles versions des outils", "nouvelle version", False),
    ("decideur", "Plateformes : Gretel, MOSTLY AI, YData", "Gretel, MOSTLY AI, YData", True),
    ("decideur", "Banque et assurance", "bank, banking, insurance, fraud", False),
]


def seed_sources():
    """Ajoute les sources de départ et met à jour celles d'une version précédente.

    Une source déjà évaluée n'est plus modifiée : les choix faits dans l'interface restent."""
    for data in taxonomy.SOURCES + taxonomy.RETIRED:
        retired = data in taxonomy.RETIRED
        source = Source.query.filter(Source.url.in_([data["url"], *data.get("was", [])])).first()
        if source and source.reliability is not None or (retired and not source):
            continue
        if not source:
            source = Source(is_active=True)
            db.session.add(source)
        source.name, source.url = data["name"], data["url"]
        source.source_type = data.get("type", source.source_type)
        for criterion, value in zip(CRITERIA, data["scores"]):
            setattr(source, criterion, value)
        source.is_formal, source.note = data["formal"], data.get("note")
        source.interval_hours = data.get("hours", 24)
        if retired:
            source.is_active, source.last_error = False, None


def seed():
    """Crée les comptes, thèmes, sources et alertes de départ. Peut être relancé sans risque."""
    for username, email, password, role in USERS:
        if not User.query.filter_by(username=username).first():
            user = User(username=username, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
    for name, data in taxonomy.THEMES.items():
        if not Theme.query.filter_by(name=name).first():
            db.session.add(Theme(name=name, description=data["description"], keywords=[
                Keyword(word=w, weight=p) for w, p in data["keywords"].items()]))
    seed_sources()
    db.session.flush()
    for username, label, terms, by_email in RULES:
        user = User.query.filter_by(username=username).first()
        if not AlertRule.query.filter_by(user_id=user.id, label=label).first():
            db.session.add(AlertRule(user_id=user.id, label=label, terms=terms, by_email=by_email))
    db.session.commit()


def import_old(path):
    """Reprend les articles du premier prototype, avec leurs sources désactivées."""
    old = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    sources, count = {}, 0
    for sid, name, url in old.execute("SELECT id, name, url FROM source"):
        source = Source.query.filter_by(url=url).first()
        if not source:
            source = Source(name=f"Prototype : {name}", url=url, source_type="RSS", is_active=False)
            db.session.add(source)
            db.session.flush()
        sources[sid] = source.id
    for title, description, url, published, collected, sid in old.execute(
            "SELECT title, description, url, published_at, collected_at, source_id FROM article"):
        key = title_key(title)
        if Article.query.filter((Article.url == url) | (Article.title_key == key)).first():
            continue
        db.session.add(Article(
            title=clean_html(title), title_key=key, url=url, description=clean_html(description),
            published_at=datetime.fromisoformat(published) if published else None,
            collected_at=datetime.fromisoformat(collected), source_id=sources[sid]))
        count += 1
    db.session.commit()
    old.close()
    return count


def register_cli(app):
    @app.cli.command("init")
    def init_command():
        """Initialise la base (comptes, thèmes, sources, alertes)."""
        seed()
        click.echo("Base initialisée.")

    @app.cli.command("collect")
    def collect_command():
        """Lance une collecte complète."""
        from app.services.pipeline import run_collection
        run = run_collection("commande")
        click.echo(f"{run.new_articles} nouveaux articles, dont {run.relevant_articles} pertinents. "
                   f"{run.alerts_created} alerte(s).")
        for error in run.errors:
            click.echo(f"  erreur : {error}")

    @app.cli.command("classify")
    def classify_command():
        """Réanalyse tous les articles."""
        from app.services.pipeline import classify_all
        click.echo(str(classify_all()))

    @app.cli.command("import-old")
    @click.argument("path", default=os.path.join("data", "ancienne_base.db"))
    def import_command(path):
        """Importe les articles du premier prototype."""
        click.echo(f"{import_old(path)} articles importés.")
