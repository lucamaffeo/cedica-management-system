from os import environ, path
from tempfile import gettempdir


def _env_bool(name, default=False):
    value = environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _env_list(name, default):
    value = environ.get(name)
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


# Claves de prueba públicas de Google: el widget siempre valida.
# Solo sirven para desarrollo local. https://developers.google.com/recaptcha/docs/faq
RECAPTCHA_TEST_SECRET_KEY = "6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe"


class Config(object):
    """ Base configuration. """
    SECRET_KEY = environ.get("SECRET_KEY")
    TESTING = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = _env_bool("SQLALCHEMY_ECHO")

    # Google
    GOOGLE_CLIENT_SECRETS_FILE = environ.get(
        "GOOGLE_CLIENT_SECRETS_FILE",
        path.join(path.dirname(__file__), 'client_secrets.json'))
    GOOGLE_OAUTH_SCOPES = [
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
        'openid'
    ]

    # MinIO / almacenamiento compatible con S3
    MINIO_SERVER = environ.get("MINIO_SERVER")
    MINIO_ACCESS_KEY = environ.get("MINIO_ACCESS_KEY")
    MINIO_SECRET_KEY = environ.get("MINIO_SECRET_KEY")
    MINIO_SECURE = _env_bool("MINIO_SECURE", True)

    # Orígenes autorizados a llamar a /api/* (el portal)
    CORS_ORIGINS = _env_list("CORS_ORIGINS", ["http://localhost:5173"])

    # reCAPTCHA del formulario de contacto del portal
    RECAPTCHA_SECRET_KEY = environ.get("RECAPTCHA_SECRET_KEY")

    # Rate limiting (Flask-Limiter). En producción con varios procesos usar
    # un backend compartido, por ejemplo: redis://localhost:6379
    RATELIMIT_STORAGE_URI = environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True

    DEMO_MODE = False

    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour
    ITEMS_PER_PAGE = 5


class ProductionConfig(Config):
    """ Production specific configuration. """
    SQLALCHEMY_DATABASE_URI = environ.get("DATABASE_URL")

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10,
        "pool_recycle": 60,
        "pool_pre_ping": True,
    }

    GOOGLE_REDIRECT_URI = environ.get("GOOGLE_REDIRECT_URI")
    DEBUG = False


class DevelopmentConfig(Config):
    """ Development environment specific configuration """
    SECRET_KEY = environ.get("SECRET_KEY", "dev-only-secret-key")

    DB_USER = environ.get("DATABASE_USERNAME", "postgres")
    DB_PASS = environ.get("DATABASE_PASSWORD", "postgres")
    DB_HOST = environ.get("DATABASE_HOST", "localhost")
    DB_PORT = environ.get("DATABASE_PORT", "5432")
    DB_NAME = environ.get("DATABASE_NAME", "grupo10")
    SQLALCHEMY_DATABASE_URI = environ.get("DATABASE_URL") or (
        f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    GOOGLE_REDIRECT_URI = environ.get(
        "GOOGLE_REDIRECT_URI", "http://localhost:5000/auth/google/callback")
    RECAPTCHA_SECRET_KEY = environ.get(
        "RECAPTCHA_SECRET_KEY", RECAPTCHA_TEST_SECRET_KEY)

    # En local se usa http://, así que la cookie no puede exigir HTTPS
    SESSION_COOKIE_SECURE = False
    DEBUG = True


class DemoConfig(Config):
    """
    Demo pública (por ejemplo en Vercel): SQLite en el directorio temporal,
    con los datos de prueba cargados al arrancar y reiniciados cada tanto.
    """
    DEMO_MODE = True
    DEMO_RESET_HOURS = float(environ.get("DEMO_RESET_HOURS", "6"))
    SQLALCHEMY_DATABASE_URI = environ.get("DATABASE_URL") or "sqlite:///" + path.join(
        gettempdir(), "cedica-demo.db").replace("\\", "/")
    # En la demo el portal usa la clave de prueba de reCAPTCHA salvo que se configure otra
    RECAPTCHA_SECRET_KEY = environ.get(
        "RECAPTCHA_SECRET_KEY", RECAPTCHA_TEST_SECRET_KEY)
    GOOGLE_REDIRECT_URI = environ.get("GOOGLE_REDIRECT_URI")
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "testing-secret-key"
    SQLALCHEMY_DATABASE_URI = environ.get("TEST_DATABASE_URL", "sqlite://")
    RECAPTCHA_SECRET_KEY = RECAPTCHA_TEST_SECRET_KEY
    SESSION_COOKIE_SECURE = False


config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "demo": DemoConfig,
}
