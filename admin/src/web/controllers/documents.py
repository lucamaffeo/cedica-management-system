import io
import logging
from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for, flash, send_file
from src.core.validation.models.document import DocumentValidator
from src.web.helpers.flash import flash_validation_errors
from src.web.helpers.documentation import clean_entity_type, has_entity_permission
from src.core.repositories import document as document_repository

bp = Blueprint("documents", __name__, url_prefix="/documents")

logger = logging.getLogger(__name__)


def _get_entity_document_or_404(entity_type, entity_id, id):
    """
    Devuelve el documento solo si pertenece a la entidad de la URL.
    Evita acceder a documentos de otra entidad cambiando el id en la URL.
    """
    document = document_repository.get_document(id)
    if not document or document.entity_type != entity_type or document.entity_id != entity_id:
        abort(404)
    return document

# list documents


@bp.get("/<string:entity_type>/<int:entity_id>/")
@clean_entity_type
@has_entity_permission("show")
def index(entity_type, entity_id):
    """
    Renderiza la página de índice de documentos con paginación y filtros.

    :param entity_type: Tipo de entidad a la que pertenece el documento.
    :param entity_id: ID de la entidad a la que pertenece el documento.
    """
    search = request.args.get("search", "")
    sort_by = request.args.get("sort_by", "title")
    direction = request.args.get("direction", "asc")
    page = request.args.get('page', 1, type=int)

    # Listar documentos por ID del jinete
    documents = document_repository.list_documents_by_id(
        entity_type, entity_id, search, sort_by, direction, page)

    if not documents.items:
        flash("No se encontraron Documentos.", "info")
    return render_template("documents/index.html", pagination=documents, entity_type=entity_type, entity_id=entity_id)

# destroy document


@bp.post("/<string:entity_type>/<int:entity_id>/<int:id>/delete")
@clean_entity_type
@has_entity_permission("update")
def delete(entity_type, entity_id, id):
    """
    Elimina un documento específico.

    :param entity_type: Tipo de entidad a la que pertenece el documento.
    :param entity_id: ID de la entidad a la que pertenece el documento.
    :param id: ID del documento a eliminar.
    """
    _get_entity_document_or_404(entity_type, entity_id, id)
    try:
        document_repository.delete_document(id)
        flash("Documento eliminado con éxito.", "info")
    except document_repository.StorageError:
        logger.exception("Error al eliminar el documento %s", id)
        flash("No se pudo eliminar el documento.", "error")
    return redirect(url_for("documents.index", entity_type=entity_type, entity_id=entity_id))

# download document


@bp.get("/<string:entity_type>/<int:entity_id>/<int:id>/dl")
@clean_entity_type
@has_entity_permission("show")
def download(entity_type, entity_id, id):
    """
    Descarga un documento específico.

    :param entity_type: Tipo de entidad a la que pertenece el documento.
    :param entity_id: ID de la entidad a la que pertenece el documento.
    :param id: ID del documento a descargar.
    """
    document = _get_entity_document_or_404(entity_type, entity_id, id)
    try:
        file_data, file_name = document_repository.download_file(document.file)
    except document_repository.StorageError:
        flash("No se pudo descargar el documento.", "error")
        return redirect(url_for("documents.index", entity_type=entity_type, entity_id=entity_id))
    return send_file(
        io.BytesIO(file_data),
        as_attachment=True,
        download_name=file_name
    )

# add document


@bp.get("/<string:entity_type>/<int:entity_id>/create")
@clean_entity_type
@has_entity_permission("update")
def add(entity_type, entity_id):
    """
    Renderiza el formulario para agregar un nuevo documento.

    :param entity_type: Tipo de entidad a la que pertenece el documento.
    :param entity_id: ID de la entidad a la que pertenece el documento.
    """
    return render_template("documents/form.html", entity_type=entity_type, entity_id=entity_id, title="Agregar documento")

# Create document


@bp.post("/<string:entity_type>/<int:entity_id>/create")
@clean_entity_type
@has_entity_permission("update")
def create(entity_type, entity_id):
    """
    Crea un nuevo documento basado en los datos del formulario.

    :param entity_type: Tipo de entidad a la que pertenece el documento.
    :param entity_id: ID de la entidad a la que pertenece el documento.
    """
    params = request.form.to_dict()
    # agregar entity_type y entity_id a los parámetros
    params['entity_type'] = entity_type
    params['entity_id'] = entity_id

    # Validar que solo uno de los campos (archivo o enlace) esté presente
    if params.get('doc_enl') == 'file':
        file = request.files.get('file')

        if not file or file.filename.strip() == '':
            flash("Debe cargar un archivo si selecciona 'Documento'.", "error")
            return redirect(url_for("documents.add", entity_type=entity_type, entity_id=entity_id))
        else:
            params['link'] = ''
            link = None
            params['filename'] = file.filename
    else:
        link = params.get('link')
        file = None
        if not link or link.strip() == '':
            flash("Debe proporcionar un enlace si selecciona 'Enlace'.", "error")
            return redirect(url_for("documents.add", entity_type=entity_type, entity_id=entity_id))

    # Llamada al validator
    validator = DocumentValidator()
    errors = validator.validate_create(params)
    if errors:
        flash_validation_errors(errors)
        return redirect(url_for("documents.add", entity_type=entity_type, entity_id=entity_id))

    # Crear el documento
    try:
        document = document_repository.create_document(
            title=params['title'],
            document_type=params['document_type'],
            file=file if file else link,
            entity_type=entity_type,
            entity_id=entity_id
        )
        flash("Documento agregado con éxito.", "success")
        return redirect(url_for("documents.index", entity_type=document.entity_type, entity_id=document.entity_id))
    except document_repository.StorageError:
        if file and not current_app.storage.client:
            # Sin MinIO configurado (por ejemplo en la demo) solo se pueden cargar enlaces
            flash("La subida de archivos no está disponible en esta instalación. Podés cargar un enlace.", "error")
        else:
            logger.exception("Error al crear un documento para %s/%s", entity_type, entity_id)
            flash("No se pudo agregar el documento.", "error")
        return redirect(url_for("documents.add", entity_type=entity_type, entity_id=entity_id))
    except Exception:
        # El detalle (p. ej. errores de MinIO) va al log, no al usuario
        logger.exception("Error al crear un documento para %s/%s", entity_type, entity_id)
        flash("No se pudo agregar el documento.", "error")
        return redirect(url_for("documents.add", entity_type=entity_type, entity_id=entity_id))
