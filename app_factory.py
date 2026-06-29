from flask import Flask

from routes.api import api_bp, seed_default_user
from routes.pages import pages_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = "truthguard-dev-secret-change-in-production"

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    with app.app_context():
        seed_default_user()

    return app
