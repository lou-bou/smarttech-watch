"""Tests fonctionnels : rôles, sécurité et scénario complet de veille."""
import os
from datetime import datetime
from email import message_from_bytes

import pytest

from app import create_app, db
from app.models import Alert, Article, CollectionRun, Report, Source, Theme, User
from app.services import collector
from app.services.alerting import create_alerts
from app.services.pipeline import run_collection
from config import TestConfig

ITEMS = [
    {"title": "Gretel launches a synthetic data generator for banks", "url": "https://ex.com/1",
     "description": "The synthetic data platform helps banking teams fight fraud. It was announced today by the firm.",
     "published_at": datetime.now()},
    {"title": "GRETEL launches a synthetic data generator for banks!", "url": "https://ex.com/1-bis",
     "description": "Doublon.", "published_at": datetime.now()},
    {"title": "Membership inference against synthetic data", "url": "https://ex.com/2",
     "description": "We show re-identification risk with differential privacy.", "published_at": datetime.now()},
    {"title": "New phone released", "url": "https://ex.com/3", "description": "A phone.", "published_at": None},
]


@pytest.fixture
def one_source(app, monkeypatch):
    first = Source.query.first()
    Source.query.filter(Source.id != first.id).update({"is_active": False})
    db.session.commit()
    monkeypatch.setattr(collector, "collect_source", lambda s, known: ITEMS)


def test_scenario_complet(app, login, one_source):
    # 1. Le professionnel de l'information collecte
    info = login("information")
    assert "Collecte lancée" in info.post("/articles/collect", follow_redirects=True).text
    assert Article.query.count() == 3  # le doublon est écarté
    assert Article.query.filter_by(is_relevant=True).count() == 2
    run = CollectionRun.query.one()
    assert (run.new_articles, run.relevant_articles, run.errors) == (3, 2, [])
    assert Alert.query.count() == run.alerts_created > 0
    assert os.listdir(app.config["OUTBOX_DIR"])  # e-mails d'alerte

    # 2. Le spécialiste valide, corrige le thème et ajoute un avis
    article = Article.query.filter_by(url="https://ex.com/1").one()
    theme = Theme.query.filter_by(name="Cas d'usage sectoriels").one()
    spec = login("specialiste")
    spec.post(f"/articles/{article.id}/review",
              data={"decision": "validated", "note": "À suivre de près", "theme_id": theme.id})
    db.session.expire_all()
    assert article.status == "validated" and article.theme_id == theme.id
    assert article.reviewed_by.username == "specialiste"

    # 3. Il crée et diffuse un bulletin
    today = datetime.now().date().isoformat()
    page = spec.post("/reports/create", data={"title": "Bulletin test", "start": "2026-01-01", "end": today,
                                              "introduction": "Synthèse été €"}, follow_redirects=True)
    assert "À suivre de près" in page.text and "Membership inference" not in page.text
    report = Report.query.one()
    before = len(os.listdir(app.config["OUTBOX_DIR"]))
    spec.post(f"/reports/{report.id}/send")
    files = sorted(os.listdir(app.config["OUTBOX_DIR"]))
    assert len(files) - before == User.query.count()
    with open(os.path.join(app.config["OUTBOX_DIR"], files[-1]), "rb") as f:
        mail = message_from_bytes(f.read())
    assert "application/pdf" in [p.get_content_type() for p in mail.walk()]

    # 4. Le décideur consulte le résultat, et seulement les articles validés
    boss = login("decideur")
    listing = boss.get("/articles/").text
    assert "Gretel launches" in listing and "Membership inference" not in listing
    other = Article.query.filter_by(url="https://ex.com/2").one()
    assert boss.get(f"/articles/{other.id}").status_code == 404
    pdf = boss.get(f"/reports/{report.id}.pdf")
    assert pdf.data.startswith(b"%PDF")


def test_seconde_collecte_sans_doublon(app, one_source):
    assert run_collection().new_articles == 3
    assert run_collection().new_articles == 0


def test_archives_ignorees(app, one_source, monkeypatch):
    old = {**ITEMS[0], "published_at": datetime(2020, 1, 1)}
    monkeypatch.setattr(collector, "collect_source", lambda s, known: [old, ITEMS[2]])
    assert run_collection().new_articles == 1


def test_source_en_panne_n_arrete_pas_les_autres(app, monkeypatch):
    def flaky(source, known):
        if source.source_type == "Website":
            raise collector.CollectError("Site indisponible")
        return ITEMS
    monkeypatch.setattr(collector, "collect_source", flaky)
    monkeypatch.setattr("app.services.pipeline.time.sleep", lambda s: None)
    run = run_collection()
    assert run.new_articles == 3
    assert len(run.errors) == Source.query.filter_by(source_type="Website").count()


PAGES = ["/", "/articles/", "/analysis/", "/reports/", "/alerts/", "/sources/", "/themes/", "/articles/export.csv",
         "/needs/", "/users/"]


@pytest.mark.parametrize("path", PAGES)
def test_connexion_obligatoire(app, path):
    response = app.test_client().get(path)
    assert response.status_code == 302 and "/login" in response.location


@pytest.mark.parametrize("user,refused", [
    ("information", {"/themes/", "/users/"}), ("specialiste", {"/sources/", "/users/"}),
    ("decideur", {"/sources/", "/themes/", "/users/"}), ("admin", {"/sources/", "/themes/", "/needs/"})])
def test_pages_par_role(login, make_article, user, refused):
    make_article(status="validated", technologies=["SDV"], metrics=["FID"], sectors=["Santé"])
    client = login(user)
    for path in PAGES:
        assert client.get(path).status_code == (403 if path in refused else 200), path


@pytest.mark.parametrize("user,path", [
    ("decideur", "/articles/collect"), ("decideur", "/articles/classify"), ("decideur", "/reports/create"),
    ("information", "/articles/classify"), ("specialiste", "/articles/collect"), ("specialiste", "/sources/add"),
    ("specialiste", "/users/create"), ("information", "/needs/create"), ("admin", "/reports/create")])
def test_actions_refusees(login, user, path):
    assert login(user).post(path).status_code == 403


def test_recherche_et_filtres(login, make_article):
    make_article("Synthetic data for banks", published_at=datetime(2026, 3, 1))
    make_article("Synthetic data for hospitals", published_at=datetime(2026, 6, 1))
    make_article("Football results", is_relevant=False)
    client = login("specialiste")
    assert "banks" in client.get("/articles/?q=banks+synthetic").text
    assert "hospitals" not in client.get("/articles/?q=banks").text
    assert "hospitals" not in client.get("/articles/?to=2026-04-01").text
    assert "Football" not in client.get("/articles/").text
    assert "Football" in client.get("/articles/?scope=off").text
    assert client.get("/articles/?q=100%25&from=abc&theme=x&page=99").status_code == 200


def test_contenu_externe_echappe(login, make_article):
    make_article("<script>alert(1)</script> synthetic data")
    assert "<script>alert(1)" not in login("specialiste").get("/articles/").text


def test_export_csv_sans_formule(login, make_article):
    make_article('=HYPERLINK("x") synthetic data')
    assert "'=HYPERLINK" in login("specialiste").get("/articles/export.csv").text


def test_csrf_actif(tmp_path):
    class Config(TestConfig):
        WTF_CSRF_ENABLED = True
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'csrf.db'}"
    assert create_app(Config).test_client().post("/login", data={}).status_code == 400


def test_redirection_externe_refusee(app):
    response = app.test_client().post("/login?next=//evil.com", data={"username": "decideur", "password": "Dec123!"})
    assert response.location == "/"


def test_alerte_d_un_autre_utilisateur(login):
    rule = User.query.filter_by(username="decideur").one()
    from app.models import AlertRule
    rule = AlertRule.query.filter_by(user_id=rule.id).first()
    assert login("information").post(f"/alerts/rules/{rule.id}/delete").status_code == 404


def test_pas_d_alerte_pour_une_archive(make_article):
    old = make_article("Gretel synthetic data platform", published_at=datetime(2020, 1, 1))
    recent = make_article("Gretel synthetic data platform two")
    create_alerts([old, recent])
    assert {a.article_id for a in Alert.query} == {recent.id}


def test_compteur_par_source(login, make_article):
    for i in range(3):
        make_article(f"Synthetic data number {i}")
    assert '<td class="num">3</td><td class="num">3</td>' in login("information").get("/sources/").text


def test_bulletin_vide_refuse(login):
    page = login("specialiste").post("/reports/create", data={"start": "2026-01-01", "end": "2026-02-01"},
                                     follow_redirects=True)
    assert "Aucun article validé" in page.text and Report.query.count() == 0
