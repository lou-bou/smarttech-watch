import time
from collections import defaultdict
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.models import User

auth = Blueprint("auth", __name__)


MAX_FAILURES, WINDOW = 10, 600  # dix échecs en dix minutes, puis il faut attendre
_failures = defaultdict(list)


def _too_many_failures(address):
    recent = [t for t in _failures.pop(address, []) if t > time.time() - WINDOW]
    if recent:
        _failures[address] = recent
    return len(recent) >= MAX_FAILURES


def safe_next(target):
    """N'accepte qu'un chemin interne, pour éviter une redirection vers un autre site."""
    if not target or "\\" in target or not target.startswith("/") or target.startswith("//"):
        return None
    parts = urlparse(target)
    return target if not parts.netloc and not parts.scheme else None


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST" and _too_many_failures(request.remote_addr):
        flash("Trop d'essais. Réessayez dans dix minutes.", "danger")
        return render_template("login.html"), 429
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
        if user and user.check_password(request.form.get("password", "")) and login_user(user):
            return redirect(safe_next(request.args.get("next")) or url_for("main.dashboard"))
        _failures[request.remote_addr].append(time.time())
        flash("Nom d'utilisateur ou mot de passe incorrect, ou compte désactivé.", "danger")
    return render_template("login.html")


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté.", "success")
    return redirect(url_for("auth.login"))


@auth.route("/newsletter", methods=["POST"])
@login_required
def newsletter():
    current_user.newsletter = not current_user.newsletter
    db.session.commit()
    flash("Vous recevrez les bulletins par e-mail." if current_user.newsletter
          else "Vous ne recevrez plus les bulletins par e-mail.", "success")
    return redirect(url_for("reports.list_reports"))
