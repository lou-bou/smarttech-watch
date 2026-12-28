from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return db.session.get(User, int(user_id))

    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.articles import articles
    from app.routes.sources import sources
    from app.routes.analysis import analysis

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(articles, url_prefix="/articles")
    app.register_blueprint(sources, url_prefix="/sources")
    app.register_blueprint(analysis, url_prefix="/analysis")

    from app import models

    with app.app_context():
        db.create_all()

    @app.errorhandler(403)
    def forbidden(error):
     from flask import render_template
     return render_template("403.html"), 403

    return app