from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

ROLE_LABELS = {
    "professionnel_information": "Professionnel de l'information",
    "specialiste_domaine": "Spécialiste du domaine",
    "decideur_strategique": "Décideur stratégique",
    "administrateur": "Administrateur",
}

STATUS_LABELS = {"pending": "En attente", "validated": "Validé", "rejected": "Rejeté"}

SOURCE_TYPES = {
    "RSS": "Flux RSS / Atom",
    "arXiv": "API arXiv (requête)",
    "Crossref": "API Crossref (requête)",
    "Website": "Site web (scraping)",
    "OpenAlex": "API OpenAlex (requête)",
    "EuropePMC": "API Europe PMC (requête)",
    "HackerNews": "API Hacker News (requête)",
    "GitHub": "Versions GitHub (propriétaire/projet)",
    "EPO": "Brevets européens (expression)",
    "Sitemap": "Plan de site (adresse#mot)",
}

# Critères d'évaluation d'une source vus en cours (chapitre 2), notés de 0 à 5
CRITERIA = {
    "authority": "Autorité",
    "freshness": "Dernière mise à jour",
    "objectivity": "Objectivité",
    "organisation": "Organisation",
}

NEED_LABELS = {"new": "Nouveau", "in_progress": "En cours", "answered": "Répondu", "decided": "Décision prise"}


def now():
    """Date UTC sans fuseau, comme toutes les dates de la base."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# 1. Utilisateurs
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    newsletter = db.Column(db.Boolean, default=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False, server_default="1")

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


# 3. Mots-clés pondérés
class Keyword(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    weight = db.Column(db.Integer, default=2, nullable=False)  # 1 faible, 2 moyen, 3 fort
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=False)


# 4. Sources d'information
class Source(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    # URL, ou requête de recherche pour les sources lues par une API
    url = db.Column(db.String(500), unique=True, nullable=False)
    source_type = db.Column(db.String(50), nullable=False)
    # Critères du cours (voir CRITERIA) ; vides tant que la source n'est pas évaluée
    authority = db.Column(db.Integer)
    freshness = db.Column(db.Integer)
    objectivity = db.Column(db.Integer)
    organisation = db.Column(db.Integer)
    is_formal = db.Column(db.Boolean, default=False, nullable=False, server_default="0")
    note = db.Column(db.String(500))
    # Délai entre deux lectures automatiques, en heures
    interval_hours = db.Column(db.Integer, default=1, nullable=False, server_default="1")
    is_active = db.Column(db.Boolean, default=True)
    last_checked = db.Column(db.DateTime)
    last_error = db.Column(db.String(300))

    articles = db.relationship("Article", backref="source")

    @property
    def reliability(self):
        """Moyenne des quatre critères, ou None si la source n'est pas évaluée."""
        values = [getattr(self, name) for name in CRITERIA]
        return None if None in values else sum(values) / len(values)

    def is_due(self):
        """Vrai si le délai est écoulé (5 minutes de marge pour la planification)."""
        return not self.last_checked or (
            now() - self.last_checked >= timedelta(hours=self.interval_hours, minutes=-5))


# 5. Articles collectés
class Article(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    title_key = db.Column(db.String(300), index=True)  # titre normalisé, pour les doublons
    description = db.Column(db.Text)
    content = db.Column(db.Text)
    url = db.Column(db.String(1000), unique=True, nullable=False)
    published_at = db.Column(db.DateTime, index=True)
    collected_at = db.Column(db.DateTime, default=now)

    # Résultats de l'analyse automatique
    summary = db.Column(db.Text)
    relevance = db.Column(db.Float, default=0.0, nullable=False)
    is_relevant = db.Column(db.Boolean, default=False, nullable=False, index=True)
    matched = db.Column(db.JSON, default=list)       # mots-clés trouvés
    technologies = db.Column(db.JSON, default=list)
    metrics = db.Column(db.JSON, default=list)
    sectors = db.Column(db.JSON, default=list)

    # Travail du spécialiste
    status = db.Column(db.String(50), default="pending", index=True)
    theme_locked = db.Column(db.Boolean, default=False, nullable=False)
    analyst_note = db.Column(db.Text)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    source_id = db.Column(db.Integer, db.ForeignKey("source.id"), nullable=False)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=True)

    reviewed_by = db.relationship("User")

    @property
    def text(self):
        return " ".join(filter(None, [self.title, self.description, self.content]))

    @property
    def status_label(self):
        return STATUS_LABELS.get(self.status, self.status)


# 6. Journal des collectes
class CollectionRun(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    started_at = db.Column(db.DateTime, default=now)
    finished_at = db.Column(db.DateTime)
    trigger = db.Column(db.String(20), default="manuel")
    new_articles = db.Column(db.Integer, default=0)
    relevant_articles = db.Column(db.Integer, default=0)
    alerts_created = db.Column(db.Integer, default=0)
    errors = db.Column(db.JSON, default=list)


# 7. Alertes
class AlertRule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    label = db.Column(db.String(150), nullable=False)
    terms = db.Column(db.String(500), nullable=False)  # séparés par des virgules
    by_email = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=now)

    user = db.relationship("User")
    alerts = db.relationship("Alert", backref="rule", cascade="all, delete-orphan")

    @property
    def term_list(self):
        return [t.strip() for t in self.terms.split(",") if t.strip()]


class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rule_id = db.Column(db.Integer, db.ForeignKey("alert_rule.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    article_id = db.Column(db.Integer, db.ForeignKey("article.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=now)
    is_read = db.Column(db.Boolean, default=False, nullable=False)

    article = db.relationship("Article")
    __table_args__ = (db.UniqueConstraint("rule_id", "article_id"),)


# 8. Bulletins de veille
class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    introduction = db.Column(db.Text)
    opportunities = db.Column(db.Text)
    threats = db.Column(db.Text)
    recommendations = db.Column(db.Text)
    scope = db.Column(db.String(200))  # thème ou secteur choisi ; vide : toute la veille
    period_start = db.Column(db.Date, nullable=False)
    period_end = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=now)
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    # Contenu figé au moment de la génération : un bulletin publié ne change plus
    payload = db.Column(db.JSON, nullable=False)
    sent_at = db.Column(db.DateTime)
    sent_to = db.Column(db.Integer, default=0)

    created_by = db.relationship("User")


# 9. Besoins de veille : point de départ et aboutissement du processus
class Need(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(300), nullable=False)
    scope = db.Column(db.Text)
    keywords = db.Column(db.String(300))
    status = db.Column(db.String(20), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=now)
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    answer = db.Column(db.Text)
    answered_at = db.Column(db.DateTime)
    handled_by_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    report_id = db.Column(db.Integer, db.ForeignKey("report.id"))
    decision = db.Column(db.Text)
    decided_at = db.Column(db.DateTime)

    created_by = db.relationship("User", foreign_keys=[created_by_id])
    handled_by = db.relationship("User", foreign_keys=[handled_by_id])
    report = db.relationship("Report")

    @property
    def status_label(self):
        return NEED_LABELS.get(self.status, self.status)

    @property
    def keyword_list(self):
        return [k.strip() for k in (self.keywords or "").split(",") if k.strip()]
