from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_app(app):

    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        _allow_iso_strings_in_sqlite_dates()

    db.init_app(app)
    config(app)

    return app


def config(app):

    @app.teardown_appcontext
    def close_session(exception=None):
        db.session.close()

    return app


def reset():
    # Drop and create with prints
    print("Dropping tables")
    db.drop_all()
    print("Creating tables")
    db.create_all()
    print("Done")


_sqlite_patched = False


def _allow_iso_strings_in_sqlite_dates():
    """
    PostgreSQL acepta fechas como texto ('2021-01-01') y la app las usa así
    (formularios, filtros y seeds). El dialecto SQLite de SQLAlchemy solo
    acepta objetos date/datetime: acá se convierten los textos ISO antes de
    enviarlos. Solo se usa con SQLite (modo demo).
    """
    global _sqlite_patched
    if _sqlite_patched:
        return
    from sqlalchemy.dialects.sqlite import base as sqlite_base

    def _wrap(type_cls, parse):
        original = type_cls.bind_processor

        def bind_processor(self, dialect):
            process = original(self, dialect)

            def coerce(value):
                if isinstance(value, str):
                    value = value.strip()
                    if not value:
                        return None
                    try:
                        value = parse(value)
                    except ValueError:
                        pass  # que lo rechace SQLAlchemy con su mensaje
                return process(value) if process else value
            return coerce

        type_cls.bind_processor = bind_processor

    _wrap(sqlite_base.DATETIME, lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")))
    _wrap(sqlite_base.DATE, lambda s: date.fromisoformat(s[:10]))
    _sqlite_patched = True
