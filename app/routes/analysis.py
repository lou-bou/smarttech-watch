from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.services.analytics import overview

analysis = Blueprint("analysis", __name__)


@analysis.route("/")
@login_required
def analyze():
    decider = current_user.role == "decideur_strategique"
    return render_template("analysis.html", decider=decider, **overview(only_validated=decider))
