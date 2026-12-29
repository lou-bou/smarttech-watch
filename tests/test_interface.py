"""Tests de l'interface : accueil par rôle, tri des articles et recherche en direct."""
import re
from datetime import timedelta

import pytest
import requests

from app.models import Article, Source, now
from app.services import collector, live
from app.services.analytics import chart_axis


@pytest.mark.parametrize("user, expected, absent", [
    ("information", "État des sources", "Articles à valider en priorité"),
    ("specialiste", "Articles à valider en priorité", "État des sources"),
    ("decideur", "Poser une question", "En direct sur le web"),
    ("admin", "Gérer les comptes", "Besoins")])
def test_accueil_par_role(login, user, expected, absent):
    page = login(user).get("/").text
    assert expected in page and absent not in page


def test_decideur_ne_voit_que_le_valide(login, make_article):
    make_article("Synthetic data waiting")
    make_article("Synthetic data approved", status="validated")
    page = login("decideur").get("/").text
    assert "Synthetic data approved" in page and "Synthetic data waiting" not in page


def test_valider_puis_annuler(login, make_article):
    article, client = make_article(), login("specialiste")
    page = client.post(f"/articles/{article.id}/review", data={"decision": "validated", "back": "/"},
                       follow_redirects=True)
    assert page.request.path == "/" and "Annuler" in page.text and article.status == "validated"
    client.post(f"/articles/{article.id}/review", data={"decision": "pending", "back": "//evil.com"})
    assert article.status == "pending"
    response = client.post(f"/articles/{article.id}/review", data={"decision": "pending", "back": "//evil.com"})
    assert response.location == f"/articles/{article.id}"


def test_detail_a_droite_de_la_liste(login, make_article):
    first = make_article("Synthetic data one", summary="Premier résumé")
    make_article("Synthetic data two", summary="Second résumé")
    client = login("specialiste")
    assert "Premier résumé" in client.get(f"/articles/?sel={first.id}").text
    panel = client.get(f"/articles/{first.id}?panel=1").text
    assert "Premier résumé" in panel and "<html" not in panel


def test_graduations():
    assert chart_axis({"series": [{"values": [70, 0]}, {"values": [36, 3]}]}) == {
        "totals": [106, 3], "ticks": [0, 25, 50, 75, 100, 125], "top": 125}
    assert chart_axis({"series": []})["top"] == 1


# Recherche en direct
def result(title, url, **values):
    return {"title": title, "url": url, "description": "Synthetic data for bank fraud detection.",
            "published_at": now() - timedelta(days=5), **values}


@pytest.fixture
def bases(monkeypatch):
    def down(*a, **k):
        raise requests.ConnectionError
    monkeypatch.setattr(collector, "read_arxiv", lambda *a, **k: iter([
        result("Synthetic fraud data", "https://ex.com/a"), result("Known synthetic data", "https://ex.com/k")]))
    monkeypatch.setattr(collector, "read_openalex", lambda *a, **k: iter([
        result("Synthetic Fraud Data", "https://ex.com/b"), result("<b>Bad</b>", "javascript:alert(1)")]))
    monkeypatch.setattr(collector, "read_europepmc", down)


def test_recherche_en_direct(login, make_article, bases):
    make_article("Known synthetic data")
    client = login("information")
    page = client.get("/articles/live?q=synthetic+fraud").text
    assert "2 résultats" in page and "Déjà dans la veille" in page  # doublon et lien douteux écartés
    assert "Pas de réponse pour le moment : Europe PMC" in page

    token = re.search(r'name="item" value="([^"]+)"', page)[1]
    answer = client.post("/articles/live/add", data={"item": token}, headers={"X-Requested-With": "fetch"})
    article = Article.query.filter_by(url="https://ex.com/a").one()
    assert answer.json["url"] == f"/articles/{article.id}"
    assert article.status == "pending" and article.is_relevant and article.theme_id and article.summary
    assert article.source.name == "arXiv : recherche en direct" and not article.source.is_active
    client.post("/articles/live/add", data={"item": token})  # deux clics : un seul article
    assert Article.query.filter_by(url="https://ex.com/a").count() == 1
    assert client.post("/articles/live/add", data={"item": token[:-2] + "xx"}).status_code == 400
    assert client.post(f"/sources/toggle/{article.source_id}").status_code == 400
    assert client.get("/sources/").status_code == 200


def test_recherche_en_direct_sans_internet(login, monkeypatch):
    def offline(*a, **k):
        raise collector.CollectError("Site introuvable")
    monkeypatch.setattr(collector, "fetch", offline)
    assert "Aucune base ne répond" in login("specialiste").get("/articles/live?q=gan").text


def test_requete_en_direct_sans_operateur(app, monkeypatch):
    seen = []
    monkeypatch.setattr(collector, "read_openalex", lambda params, **k: seen.append(params["filter"]) or [])
    monkeypatch.setattr(collector, "read_arxiv", lambda *a, **k: [])
    monkeypatch.setattr(collector, "read_europepmc", lambda *a, **k: [])
    live.search('bank OR (fraud), "x":y')
    assert "title_and_abstract.search:bank or fraud x y," in seen[0]
    assert live.search("  !? ") == ([], {}) and Source.query.filter_by(source_type=live.LIVE_TYPE).count() == 0


@pytest.mark.parametrize("user", ["decideur", "admin"])
def test_recherche_en_direct_reservee_a_l_equipe(login, user):
    assert login(user).get("/articles/live?q=gan").status_code == 403


# Mise en ligne
def test_connexions_ratees_limitees(app):
    client = app.test_client()
    data = {"username": "decideur", "password": "faux"}
    assert [client.post("/login", data=data).status_code for _ in range(11)] == [200] * 10 + [429]
    assert client.post("/login", data={**data, "password": "Dec123!"}).status_code == 429
    other = {"REMOTE_ADDR": "203.0.113.9"}  # un autre visiteur n'est pas bloqué
    assert client.post("/login", data={**data, "password": "Dec123!"}, environ_overrides=other).status_code == 302


def test_bandeau_et_en_tetes(app):
    app.config["NOTICE"] = "Copie d'essai"
    page = app.test_client().get("/login")
    assert "Copie d&#39;essai" in page.text and page.headers["X-Frame-Options"] == "DENY"
