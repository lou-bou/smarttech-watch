"""Gestion des comptes, réservée à l'administrateur. Il n'y a pas d'inscription publique."""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.decorators import roles_required
from app.models import ROLE_LABELS, User

users = Blueprint("users", __name__)

MIN_PASSWORD = 8


def _valid_email(email):
    return len(email) <= 150 and re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", email)


def _back():
    return redirect(url_for("users.list_users"))


@users.route("/")
@roles_required("administrateur")
def list_users():
    return render_template("users.html", min_password=MIN_PASSWORD,
                           users=User.query.order_by(User.is_active.desc(), User.username).all())


@users.route("/create", methods=["POST"])
@roles_required("administrateur")
def create():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    password, role = request.form.get("password", ""), request.form.get("role")
    if not re.fullmatch(r"[\w.-]{3,100}", username):
        flash("Le nom doit avoir au moins 3 caractères : lettres, chiffres, point, tiret.", "danger")
    elif not _valid_email(email):
        flash("Adresse e-mail incorrecte.", "danger")
    elif role not in ROLE_LABELS:
        flash("Choisissez un rôle.", "danger")
    elif len(password) < MIN_PASSWORD:
        flash(f"Le mot de passe doit avoir au moins {MIN_PASSWORD} caractères.", "danger")
    elif User.query.filter((User.username == username) | (User.email == email)).first():
        flash("Ce nom ou cette adresse est déjà utilisé.", "warning")
    else:
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"Compte {username} créé.", "success")
    return _back()


@users.route("/<int:user_id>/role", methods=["POST"])
@roles_required("administrateur")
def change_role(user_id):
    user, role = db.get_or_404(User, user_id), request.form.get("role")
    if user.id == current_user.id:  # il reste ainsi toujours un administrateur
        flash("Vous ne pouvez pas changer votre propre rôle.", "warning")
    elif role in ROLE_LABELS:
        user.role = role
        db.session.commit()
        flash(f"{user.username} : {ROLE_LABELS[role]}.", "success")
    return _back()


@users.route("/<int:user_id>/email", methods=["POST"])
@roles_required("administrateur")
def change_email(user_id):
    user, email = db.get_or_404(User, user_id), request.form.get("email", "").strip().lower()
    if not _valid_email(email):
        flash("Adresse e-mail incorrecte.", "danger")
    elif User.query.filter(User.email == email, User.id != user.id).first():
        flash("Cette adresse est déjà utilisée.", "warning")
    else:
        user.email = email
        db.session.commit()
        flash(f"Adresse de {user.username} changée.", "success")
    return _back()


@users.route("/<int:user_id>/password", methods=["POST"])
@roles_required("administrateur")
def reset_password(user_id):
    user, password = db.get_or_404(User, user_id), request.form.get("password", "")
    if len(password) < MIN_PASSWORD:
        flash(f"Le mot de passe doit avoir au moins {MIN_PASSWORD} caractères.", "danger")
    else:
        user.set_password(password)
        db.session.commit()
        flash(f"Mot de passe de {user.username} changé.", "success")
    return _back()


@users.route("/<int:user_id>/toggle", methods=["POST"])
@roles_required("administrateur")
def toggle(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("Vous ne pouvez pas désactiver votre propre compte.", "warning")
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f"Compte {user.username} {'activé' if user.is_active else 'désactivé'}.", "success")
    return _back()
