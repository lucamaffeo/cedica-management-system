import logging

import requests
from flask import Blueprint, current_app, jsonify, request

from src.core.repositories import contact
from src.web.extensions import csrf, limiter
from src.web.schemas.messages import message_schema

bp = Blueprint("messages_api", __name__, url_prefix="/api/messages")

# La API la consume el portal (otro origen, sin cookies de sesión):
# se protege con reCAPTCHA + rate limiting en lugar de token CSRF.
csrf.exempt(bp)

logger = logging.getLogger(__name__)

RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"


def _verify_recaptcha(token):
    """Valida el token del widget reCAPTCHA contra la API de Google."""
    secret = current_app.config.get("RECAPTCHA_SECRET_KEY")
    if not secret:
        logger.error("RECAPTCHA_SECRET_KEY no configurada: se rechaza el mensaje.")
        return False
    if not token:
        return False
    try:
        response = requests.post(
            RECAPTCHA_VERIFY_URL,
            data={"secret": secret, "response": token,
                  "remoteip": request.remote_addr},
            timeout=5,
        )
        return bool(response.json().get("success"))
    except (requests.RequestException, ValueError):
        logger.exception("No se pudo verificar el reCAPTCHA.")
        return False


@bp.route("", methods=["POST"])
@limiter.limit("5 per minute; 30 per hour")
def handle_messages():
    attributes = request.get_json(silent=True)
    if not isinstance(attributes, dict):
        return jsonify({"errors": {"general": ["El cuerpo debe ser JSON."]}}), 400

    recaptcha_token = attributes.pop("recaptcha_token", None)
    if not _verify_recaptcha(recaptcha_token):
        return jsonify({"errors": {"recaptcha": ["Verificación reCAPTCHA inválida."]}}), 400

    # Validar datos del formulario
    errors = message_schema.validate(attributes)
    if errors:
        return jsonify({"errors": errors}), 400

    # Crear el mensaje en la base de datos
    kwargs = message_schema.load(attributes)
    new_message = contact.create_contact(**kwargs)
    data = message_schema.dump(new_message)
    return jsonify(data), 201
