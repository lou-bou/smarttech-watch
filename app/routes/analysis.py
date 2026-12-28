from flask import Blueprint

analysis = Blueprint("analysis", __name__)

@analysis.route("/")
def analyze():
    return "Analyse des informations"