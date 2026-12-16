from dataclasses import dataclass
from flask import jsonify, render_template, request


@dataclass
class Error:
    code: int
    message: str
    description: str


def _render(error):
    # La API devuelve JSON; el panel, la página de error
    if request.path.startswith("/api/"):
        return jsonify({"errors": {"general": [error.description]}}), error.code
    return render_template('error.html', error=error), error.code


def error_not_found(e):
    return _render(Error(404, "No encontrado",
                         "La página solicitada no existe."))


def forbidden(e):
    return _render(Error(403, "Prohibido",
                         "No tenés permisos para acceder a esta página."))


def error_unauthorized(e):
    return _render(Error(401, "No autorizado",
                         "Tenés que iniciar sesión para ver esta página."))


def too_many_requests(e):
    return _render(Error(429, "Demasiados intentos",
                         "Hiciste demasiados pedidos seguidos. Esperá un momento y volvé a intentar."))


def bad_request(e):
    # Incluye los errores de token CSRF inválido o vencido
    return _render(Error(400, "Solicitud inválida",
                         "El formulario expiró o no es válido. Volvé a cargar la página e intentá de nuevo."))
