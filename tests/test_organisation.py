"""Tests des besoins, des comptes, des bulletins ciblés et de la mise à jour de la base."""
import sqlite3
from datetime import datetime, timedelta

import pytest

from app import create_app, db
from app.cli import seed
from app.models import Need, Report, Source, Theme, User, now
from app.services import taxonomy
from app.services.analytics import share_of_voice
from app.services.pipeline import run_collection
from app.services.reporting import render_pdf
from config import TestConfig


# Besoins : du besoin à la décision
def test_du_besoin_a_la_decision(login):
    boss, info = login("decideur"), login("information")
    boss.post("/needs/create", data={"question": "Quel outil pour tester la fraude ?", "keywords": "fraud, bank"})
    need = Need.query.one()
    assert need.status == "new" and need.keyword_list == ["fraud", "bank"]
    assert 'Besoins <span class="badge' in info.get("/").text

    boss.post(f"/needs/{need.id}/decide", data={"decision": "Trop tôt"})
    assert need.decision is None  # pas de décision sans réponse
    info.post(f"/needs/{need.id}/start")
    assert need.status == "in_progress" and need.handled_by.username == "information"
    info.post(f"/needs/{need.id}/answer", data={"answer": ""})
    assert need.status == "in_progress"  # réponse vide refusée
    login("specialiste").post(f"/needs/{need.id}/answer", data={"answer": "Voir CTGAN"})
    assert need.status == "answered"
    assert 'Besoins <span class="badge' in boss.get("/").text

    boss.post(f"/needs/{need.id}/decide", data={"decision": "Essai de deux mois"})
    assert need.status == "decided"
    info.post(f"/needs/{need.id}/answer", data={"answer": "Autre"})
    assert need.answer == "Voir CTGAN"  # besoin clos
    assert "Essai de deux mois" in info.get("/needs/").text


def test_decision_d_un_autre_decideur(login):
    other = User(username="autre", email="autre@ex.com", role="decideur_strategique")
    other.set_password("motdepasse")
    db.session.add(other)
    db.session.flush()
    db.session.add(Need(question="Q", status="answered", created_by_id=other.id))
    db.session.commit()
    assert login("decideur").post("/needs/1/decide", data={"decision": "x"}).status_code == 404


# Comptes
def test_gestion_des_comptes(app, login):
    admin = login("admin")
    data = {"username": "nadia", "email": "nadia@ex.com", "password": "motdepasse", "role": "specialiste_domaine"}
    admin.post("/users/create", data=data)
    user = User.query.filter_by(username="nadia").one()
    client = app.test_client()
    client.post("/login", data=data)
    assert client.get("/themes/").status_code == 200

    admin.post(f"/users/{user.id}/role", data={"role": "decideur_strategique"})
    assert client.get("/themes/").status_code == 403
    admin.post(f"/users/{user.id}/password", data={"password": "nouveau-mdp"})
    assert user.check_password("nouveau-mdp")

    admin.post(f"/users/{user.id}/toggle")
    assert client.get("/").status_code == 302  # la session ouverte est coupée
    assert "incorrect" in app.test_client().post("/login", data={**data, "password": "nouveau-mdp"}).text


@pytest.mark.parametrize("change", [
    {"username": "a"}, {"email": "pas-une-adresse"}, {"password": "court"}, {"role": "chef"}, {"username": "decideur"}])
def test_compte_invalide_refuse(login, change):
    before = User.query.count()
    login("admin").post("/users/create", data={
        "username": "nadia", "email": "nadia@ex.com", "password": "motdepasse", "role": "specialiste_domaine", **change})
    assert User.query.count() == before


def test_l_administrateur_garde_son_compte(login):
    admin, user = login("admin"), User.query.filter_by(username="admin").one()
    admin.post(f"/users/{user.id}/toggle")
    admin.post(f"/users/{user.id}/role", data={"role": "decideur_strategique"})
    assert user.is_active and user.role == "administrateur"


def test_changement_d_adresse(login):
    admin, user = login("admin"), User.query.filter_by(username="decideur").one()
    admin.post(f"/users/{user.id}/email", data={"email": "Nadia@Ex.com"})
    assert user.email == "nadia@ex.com"
    for refused in ("pas-une-adresse", "admin@smarttech.example"):  # incorrecte, puis déjà utilisée
        admin.post(f"/users/{user.id}/email", data={"email": refused})
        assert user.email == "nadia@ex.com"


def test_envoi_reel_sans_les_adresses_de_demonstration(app, login, make_article, monkeypatch):
    sent = []

    class FakeSmtp:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def starttls(self): pass
        def login(self, *args): pass
        def send_message(self, message): sent.append(message["To"])
    monkeypatch.setattr("app.services.mailer.smtplib.SMTP", FakeSmtp)
    app.config["SMTP_HOST"] = "smtp.test"
    User.query.filter_by(username="decideur").one().email = "nadia@ex.com"
    make_article(status="validated")
    today = str(datetime.now().date())
    spec = login("specialiste")
    spec.post("/reports/create", data={"start": today, "end": today})
    page = spec.post(f"/reports/{Report.query.one().id}/send", follow_redirects=True).text
    assert sent == ["nadia@ex.com"] and Report.query.one().sent_to == 1
    assert "à 1 abonné(s)" in page and "3 adresse(s) de démonstration" in page


# Bulletins et part de voix
def test_bulletin_par_secteur(login, make_article):
    make_article("Synthetic data for banks", status="validated", sectors=["Banque et finance"])
    make_article("Synthetic data for hospitals", status="validated", sectors=["Santé"])
    today = datetime.now().date()
    page = login("specialiste").post("/reports/create", data={
        "start": str(today - timedelta(days=2)), "end": str(today), "sector": "Santé",
        "opportunities": "Partager des données", "threats": "Réidentification"}, follow_redirects=True).text
    assert "hospitals" in page and "for banks" not in page
    assert "Partager des données" in page and "Menaces" in page and "Recommandations" not in page
    assert render_pdf(Report.query.one()).startswith(b"%PDF")


def test_part_de_voix_sans_les_canaux_de_l_editeur(make_article):
    own = Source.query.filter_by(name="GitHub : SDV").one()
    a = make_article("SDV : nouvelle version", technologies=["SDV"])
    a.source_id = own.id
    db.session.commit()
    others = [make_article(f"Synthetic data {i}", technologies=t) for i, t in enumerate(
        [["SDV", "Gretel", "GAN"], ["Gretel"], ["Gretel"]])]
    assert share_of_voice([a, *others]) == [("Gretel", 3, 0.75), ("SDV", 1, 0.25)]


# Sources
def test_sources_de_depart(app):
    assert Source.query.filter_by(is_active=True).count() == len(taxonomy.SOURCES) == 23
    assert all(s.reliability is not None for s in Source.query)
    assert {s.is_formal for s in Source.query} == {True, False}


def test_delai_de_lecture(app, monkeypatch):
    Source.query.update({"last_checked": now() - timedelta(hours=2)})
    db.session.commit()
    read = []
    monkeypatch.setattr("app.services.collector.collect_source", lambda s, known: read.append(s.name) or [])
    monkeypatch.setattr("app.services.pipeline.time.sleep", lambda s: None)
    run_collection("planifié")
    assert "Google News : données synthétiques" in read and "Office européen des brevets" not in read
    read.clear()
    run_collection("manuel")
    assert "Office européen des brevets" in read


def test_mise_a_jour_d_une_ancienne_base(tmp_path):
    path = tmp_path / "ancienne.db"
    old = sqlite3.connect(path)
    old.executescript("""
        CREATE TABLE source (id INTEGER PRIMARY KEY, name VARCHAR(150) NOT NULL, url VARCHAR(500) NOT NULL UNIQUE,
            source_type VARCHAR(50) NOT NULL, reliability INTEGER NOT NULL, is_active BOOLEAN,
            last_checked DATETIME, last_error VARCHAR(300));
        INSERT INTO source VALUES
            (1, 'GitHub : SDV', 'https://github.com/sdv-dev/SDV/releases.atom', 'RSS', 5, 1, NULL, NULL),
            (2, 'Blog Tonic.ai', 'https://www.tonic.ai/blog', 'Website', 3, 1, NULL, NULL);
        CREATE TABLE user (id INTEGER PRIMARY KEY, username VARCHAR(100) NOT NULL UNIQUE, email VARCHAR(150) NOT NULL,
            password_hash VARCHAR(255) NOT NULL, role VARCHAR(50) NOT NULL, newsletter BOOLEAN NOT NULL);
        INSERT INTO user VALUES (1, 'decideur', 'd@ex.com', 'x', 'decideur_strategique', 1);""")
    old.close()

    class Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"
    app = create_app(Config)
    with app.app_context():
        seed()
        sdv, tonic = db.session.get(Source, 1), db.session.get(Source, 2)
        assert (sdv.source_type, sdv.url, sdv.is_active) == ("GitHub", "sdv-dev/SDV", True)
        assert not tonic.is_active and tonic.reliability == 2.75
        assert db.session.get(User, 1).is_active
        tonic.is_active = True  # un choix fait ensuite dans l'interface n'est pas annulé
        db.session.commit()
        seed()
        assert tonic.is_active and Theme.query.count() == 4
        db.session.remove()
        db.engine.dispose()


def test_recherche_titre_d_abord(login, make_article):
    make_article(title="Vendor risk in banks", description="It mentions fraud once.",
                 published_at=datetime(2026, 12, 20))
    make_article(title="Synthetic data for bank fraud", description="Synthetic records.",
                 published_at=datetime(2026, 1, 5))
    client = login("specialiste")
    page = client.get("/articles/?q=fraud&scope=all").text
    assert page.index("Synthetic data for bank fraud") < page.index("Vendor risk in banks")
    page = client.get("/articles/?q=fraud&scope=all&sort=recent").text
    assert page.index("Vendor risk in banks") < page.index("Synthetic data for bank fraud")
