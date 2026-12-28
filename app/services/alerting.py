"""Alertes : chaque règle surveille des termes dans les nouveaux articles pertinents."""
import logging
from collections import defaultdict
from datetime import timedelta

from flask import render_template

from app import db
from app.models import Alert, AlertRule, User, now
from app.services.mailer import send_mail
from app.services.text import word_regex

log = logging.getLogger(__name__)

MAX_AGE = timedelta(days=30)  # une alerte signale une nouveauté, pas une archive


def matches(rule, article):
    return any(word_regex(term).search(article.text) for term in rule.term_list)


def create_alerts(articles):
    articles = [a for a in articles if a.published_at and a.published_at >= now() - MAX_AGE]
    created = 0
    to_mail = defaultdict(list)
    for rule in AlertRule.query.join(User).filter(User.is_active):
        for article in articles:
            if not matches(rule, article):
                continue
            db.session.add(Alert(rule_id=rule.id, user_id=rule.user_id, article_id=article.id))
            created += 1
            if rule.by_email:
                to_mail[rule].append(article)
    db.session.commit()

    for rule, found in to_mail.items():  # un seul message par règle et par collecte
        try:
            send_mail(
                rule.user.email, f"Alerte de veille : {rule.label} ({len(found)})",
                "\n\n".join(f"{a.title}\n{a.url}" for a in found),
                render_template("mail_alert.html", rule=rule, articles=found))
        except OSError as e:  # SMTP indisponible : l'alerte reste visible dans l'application
            log.warning("E-mail d'alerte non envoyé : %s", e)
    return created
