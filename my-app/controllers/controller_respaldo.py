from flask import (
    Blueprint, render_template, request, session, redirect, url_for, jsonify,
    send_from_directory, flash
)
import os
import logging
from datetime import datetime
from models.model_respaldo import RespaldoModel
from services.bitacora_service import BitacoraService

respaldo_bp = Blueprint('respaldo_bp', __name__, template_folder='../vista', url_prefix='/respaldo')
modelo_respaldo = RespaldoModel()
CARPETA_RESPALDOS = modelo_respaldo.get_carpeta_respaldos()
logger = logging.getLogger(__name__)


def _es_administrador():
    rol = str(session.get('rol', '')).strip().casefold()
    return rol in {'administrador', 'super usuario'}


def _serializar_respaldo(r):
    r = dict(r)
    r['tamano_formateado'] = modelo_respaldo.formatear_tamano(r.get('tamano', 0) or 0)
    r['puede_eliminar'] = (
        r.get('base_datos') not in {'seguridad', 'ambas'} or _es_administrador()
    )
    r['puede_descargar'] = (
        r.get('base_datos') not in {'seguridad', 'ambas'} or _es_administrador()
    )
    if r.get('fecha_respaldo'):
        r['fecha_respaldo'] = r['fecha_respaldo'].isoformat()
    return r


@respaldo_bp.route('', methods=['GET'])
@respaldo_bp.route('/', methods=['GET'])
def listar_respaldos_view():
    if 'conectado' not in session:
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    respaldos = modelo_respaldo.listar_respaldos()
    return render_template('respaldo/form_respaldo.html', respaldos=respaldos)


@respaldo_bp.route('/api/listar-json', methods=['GET'])
def api_listar_respaldos():
    if 'conectado' not in session:
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 401

    respaldos = modelo_respaldo.listar_respaldos()
    respaldos = [_serializar_respaldo(r) for r in respaldos]
    return jsonify({'status': 'success', 'respaldos': respaldos})


@respaldo_bp.route('/exportar', methods=['POST'])
def exportar_respaldo():
    if 'conectado' not in session:
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 401

    try:
        base_datos = request.form.get('base_datos', 'principal')
        if base_datos not in {'principal', 'seguridad', 'ambas'}:
            return jsonify({'status': 'error', 'message': 'Base de datos no válida.'}), 400
        if base_datos in {'seguridad', 'ambas'} and not _es_administrador():
            return jsonify({
                'status': 'error',
                'message': 'Solo un administrador o super usuario puede exportar la base de seguridad.'
            }), 403
        descripcion = request.form.get('descripcion', '')
        nombre_archivo = request.form.get('nombre_archivo', '').strip()
        resultado = modelo_respaldo.crear_respaldo(
            descripcion, session.get('id'), nombre_archivo, base_datos
        )
        logger.info(
            'Respaldo exportado por usuario %s: base=%s archivo=%s',
            session.get('id'), base_datos, resultado['nombre_archivo'],
        )
        try:
            BitacoraService.registrar_accion(
                session, 'Respaldos', 'CREAR',
                f"Generó respaldo de {base_datos}: {resultado['nombre_archivo']}"
            )
        except Exception:
            logger.exception('No se pudo registrar la exportación en la bitácora.')
        return jsonify({
            'status': 'success',
            'message': f"Respaldo de {base_datos} generado correctamente.",
            'base_datos': base_datos,
            'download_url': url_for('respaldo_bp.descargar_respaldo', nombre_archivo=resultado['nombre_archivo'])
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@respaldo_bp.route('/descargar/<string:nombre_archivo>', methods=['GET'])
def descargar_respaldo(nombre_archivo):
    if 'conectado' not in session:
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    if os.path.basename(nombre_archivo) != nombre_archivo:
        return jsonify({'status': 'error', 'message': 'Nombre de archivo inválido.'}), 400
    registro = next(
        (
            respaldo for respaldo in modelo_respaldo.listar_respaldos()
            if respaldo.get('nombre_archivo') == nombre_archivo
        ),
        None,
    )
    if not registro:
        flash('El archivo de respaldo no existe o no está registrado.', 'error')
        return redirect(url_for('respaldo_bp.listar_respaldos_view'))
    if registro.get('base_datos') in {'seguridad', 'ambas'} and not _es_administrador():
        flash('Solo un administrador o super usuario puede descargar este respaldo.', 'error')
        return redirect(url_for('respaldo_bp.listar_respaldos_view'))
    ruta = os.path.join(CARPETA_RESPALDOS, nombre_archivo)
    if not os.path.isfile(ruta):
        flash('El archivo de respaldo no existe.', 'error')
        return redirect(url_for('respaldo_bp.listar_respaldos_view'))
    return send_from_directory(
        CARPETA_RESPALDOS, nombre_archivo, as_attachment=True, download_name=nombre_archivo
    )


@respaldo_bp.route('/importar', methods=['POST'])
def importar_respaldo():
    if 'conectado' not in session:
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 401
    if not _es_administrador():
        return jsonify({
            'status': 'error',
            'message': 'Solo un administrador o super usuario puede restaurar respaldos.'
        }), 403

    archivo = request.files.get('archivo')
    if not archivo or archivo.filename == '':
        return jsonify({'status': 'error', 'message': 'Debe seleccionar un archivo .sql o .zip'}), 400

    extension = os.path.splitext(archivo.filename)[1].lower()
    if extension not in {'.sql', '.zip'}:
        return jsonify({'status': 'error', 'message': 'El archivo debe tener extensión .sql o .zip'}), 400
    base_datos = request.form.get('base_datos', 'principal')
    if base_datos not in {'principal', 'seguridad', 'ambas'}:
        return jsonify({'status': 'error', 'message': 'Base de datos no válida.'}), 400
    if (extension == '.zip' and base_datos != 'ambas') or (
        extension == '.sql' and base_datos == 'ambas'
    ):
        return jsonify({
            'status': 'error',
            'message': 'Los archivos .sql restauran una base; los .zip restauran ambas.'
        }), 400

    descripcion = request.form.get('descripcion', '')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    nombre_archivo = f'importado_{timestamp}{extension}'
    ruta_temporal = os.path.join(CARPETA_RESPALDOS, nombre_archivo)
    importacion_completada = False

    try:
        os.makedirs(CARPETA_RESPALDOS, exist_ok=True)
        archivo.save(ruta_temporal)
        resultado = modelo_respaldo.importar_respaldo(
            ruta_temporal, descripcion, session.get('id'), base_datos
        )
        importacion_completada = True
        logger.info(
            'Respaldo restaurado por usuario %s: base=%s archivo=%s respaldos_previos=%s',
            session.get('id'), base_datos, nombre_archivo,
            resultado.get('respaldos_previos', []),
        )
        try:
            BitacoraService.registrar_accion(
                session, 'Respaldos', 'EDITAR',
                f'Restauró respaldo de {base_datos}: {nombre_archivo}'
            )
        except Exception:
            logger.exception('No se pudo registrar la restauración en la bitácora.')
        mensaje = (
            f"Respaldo de {base_datos} importado correctamente. "
            f"Copias preventivas: {', '.join(resultado.get('respaldos_previos', []))}."
        )
        if resultado.get('advertencia'):
            mensaje += f" {resultado['advertencia']}"
            return jsonify({'status': 'success', 'warning': True, 'message': mensaje})
        return jsonify({
            'status': 'success',
            'message': mensaje
        })
    except Exception as e:
        if not importacion_completada and os.path.exists(ruta_temporal):
            try:
                os.remove(ruta_temporal)
            except OSError:
                logger.exception('No se pudo eliminar el archivo de importación fallida.')
        return jsonify({'status': 'error', 'message': str(e)}), 500


@respaldo_bp.route('/eliminar/<int:id_respaldo>', methods=['DELETE'])
def eliminar_respaldo(id_respaldo):
    if 'conectado' not in session:
        return jsonify({'status': 'error', 'message': 'No autorizado'}), 401

    try:
        respaldo = modelo_respaldo.obtener_por_id(id_respaldo)
        if not respaldo:
            return jsonify({'status': 'error', 'message': 'No se encontró el respaldo.'}), 404
        if respaldo.get('base_datos') in {'seguridad', 'ambas'} and not _es_administrador():
            return jsonify({
                'status': 'error',
                'message': 'Solo un administrador o super usuario puede eliminar este respaldo.'
            }), 403
        exito = modelo_respaldo.eliminar_respaldo(id_respaldo)
        if exito:
            BitacoraService.registrar_accion(
                session, 'Respaldos', 'ELIMINAR',
                f'Eliminó el respaldo ID: {id_respaldo}'
            )
            return jsonify({'status': 'success', 'message': 'Respaldo eliminado correctamente.'})
        return jsonify({'status': 'error', 'message': 'No se encontró el respaldo o no se pudo eliminar.'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
