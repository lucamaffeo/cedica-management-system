from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

# Protección CSRF para todos los formularios POST del panel de administración.
csrf = CSRFProtect()

# Límite de pedidos por IP. Sin límites globales: se aplican por ruta
# (login, formulario de contacto) con el decorador @limiter.limit(...).
limiter = Limiter(key_func=get_remote_address)
