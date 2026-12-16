import logging
from os import environ

from flask import Flask, session
from flask import render_template
from flask_cors import CORS

from src.core import database, seeds
from src.core.config import config
from src.core.repositories.riders import has_assignment
from src.core.repositories.user import has_permission
from src.web.api import register_api_blueprints
from src.web.controllers import register_blueprints
from src.web.extensions import csrf, limiter
from src.web.handlers import error
from src.web.storage import storage

logging.basicConfig()


def create_app(env=None, static_folder="../../public/static"):
    env = env or environ.get("FLASK_ENV", "development")
    if env not in config:
        raise RuntimeError(
            f"FLASK_ENV inválido: '{env}'. Opciones: {', '.join(config)}")

    # Los estáticos viven en public/static: en local los sirve Flask y en
    # Vercel los sirve la CDN directamente desde public/, con la misma URL.
    app = Flask(__name__, static_folder=static_folder, static_url_path="/static")
    app.config.from_object(config[env])

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Falta la variable de entorno SECRET_KEY.")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("Falta la variable de entorno DATABASE_URL.")

    if app.config.get("SQLALCHEMY_ECHO"):
        logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

    # La API pública solo acepta pedidos del portal
    CORS(app, resources={
         r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    csrf.init_app(app)
    limiter.init_app(app)

    database.init_app(app)

    # Initialize storage
    storage.init_app(app)

    @app.after_request
    def set_security_headers(response):
        # Evita que otro sitio muestre el panel dentro de un iframe (clickjacking)
        response.headers.setdefault("X-Frame-Options", "DENY")
        # El navegador no adivina tipos de archivo (p. ej. un .txt ejecutado como script)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        # No filtrar URLs internas del panel a otros sitios
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.template_filter('merge')
    def _jinja2_merge(dict1, dict2):
        """Merge two dictionaries."""
        return {**dict1, **dict2}

    @app.context_processor
    def inject_user():
        # Retrieve the user dictionary from session
        user_id = session.get('user_id')
        if user_id:
            return {'user_id': user_id}
        return {}

    @app.context_processor
    def inject_has_permission():
        return dict(has_permission=has_permission)

    @app.route("/")
    def home():
        return render_template("home.html")

    register_blueprints(app)
    register_api_blueprints(app)

    app.register_error_handler(404, error.error_not_found)

    app.register_error_handler(403, error.forbidden)

    app.register_error_handler(401, error.error_unauthorized)

    app.register_error_handler(429, error.too_many_requests)

    app.register_error_handler(400, error.bad_request)

    app.jinja_env.globals.update(has_assignment=has_assignment)

    if app.config.get("DEMO_MODE"):
        from src.web import demo
        demo.init_app(app)

    @app.cli.command(name="reset-db")
    def reset_db():
        database.reset()

    @app.cli.command(name="seeds-db")
    def seeds_db():
        seeds.run()

    return app
