from functools import wraps
from flask import abort, session

from src.core.repositories import user as user_repository

# Tipo de entidad en la URL -> prefijo de sus permisos (horse_show, rider_update...)
ENTITY_PERMISSION_PREFIX = {
    "horses": "horse",
    "employees": "employee",
    "riders": "rider",
}
ALLOWED_ENTITIES = set(ENTITY_PERMISSION_PREFIX)


def clean_entity_type(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        entity_type = kwargs.get('entity_type', '').strip().replace(
            " ", "_").replace("%20", "")
        if entity_type not in ALLOWED_ENTITIES:  # Validar entidad permitida
            abort(403)  # Retorna error 403 Forbidden si no tiene permiso
        kwargs['entity_type'] = entity_type
        return f(*args, **kwargs)
    return decorated_function


def has_entity_permission(action):
    """
    Exige el permiso de la entidad dueña del documento.
    Ej.: con action="show" sobre /documents/horses/... se requiere "horse_show".
    Debe ir debajo de @clean_entity_type, que valida el tipo de entidad.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = session.get("user_id")
            if user_id is None:
                abort(401)
            prefix = ENTITY_PERMISSION_PREFIX[kwargs["entity_type"]]
            if not user_repository.has_permission(user_id, f"{prefix}_{action}"):
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
