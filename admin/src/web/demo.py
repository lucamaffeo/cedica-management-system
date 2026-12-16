"""
Modo demo: base SQLite que se crea con los datos de prueba al arrancar
y se reinicia sola cada DEMO_RESET_HOURS horas.

En Vercel cada instancia tiene su propio /tmp, así que cada una arranca con
su copia fresca de la base: los cambios que haga un visitante duran mientras
viva esa instancia o hasta el próximo reinicio programado.
"""
import logging
import threading
import time

from sqlalchemy import inspect

from src.core import database, seeds
from src.core.database import db

logger = logging.getLogger(__name__)

_lock = threading.Lock()


def _seed(app):
    database.reset()
    seeds.run()
    app.config["DEMO_SEEDED_AT"] = time.time()


def init_app(app):
    with app.app_context():
        if not inspect(db.engine).has_table("users"):
            logger.info("Demo: creando base y cargando datos de prueba")
            _seed(app)
        else:
            app.config["DEMO_SEEDED_AT"] = time.time()

    reset_after = app.config.get("DEMO_RESET_HOURS", 0) * 3600

    @app.before_request
    def reset_demo_if_due():
        if reset_after <= 0:
            return
        if time.time() - app.config["DEMO_SEEDED_AT"] < reset_after:
            return
        if not _lock.acquire(blocking=False):
            return  # otro pedido ya está reiniciando
        try:
            if time.time() - app.config["DEMO_SEEDED_AT"] >= reset_after:
                logger.info("Demo: reiniciando datos")
                db.session.remove()
                _seed(app)
        except Exception:
            logger.exception("Demo: no se pudo reiniciar la base; se reintenta en el próximo pedido")
        finally:
            _lock.release()
