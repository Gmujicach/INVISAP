"""
Controller de Empleados - Implementa comunicación asíncrona con Fetch/Ajax.
Estrategia de Respuesta Dual (Fallback): detecta X-Requested-With / JSON
y responde JSON para async, flash+redirect para tradicional.
"""
from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from models.model_empleados import EmpleadoModel
from services.bitacora_service import BitacoraService

empleado_bp = Blueprint('empleado_bp', __name__, template_folder='../vista', url_prefix='/empleados')


def _is_async_request(request):
    """Detecta si la petición es asíncrona (Fetch/AJAX)."""
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json


# ========== RUTAS DE VISTAS (GET) ==========

@empleado_bp.route('', methods=['GET'])
@empleado_bp.route('/', methods=['GET'])
def list_empleados():
    """Muestra el listado de empleados activos paginados."""
    if 'conectado' not in session:
        if _is_async_request(request):
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    modelo = EmpleadoModel()
    empleados = modelo.obtener_empleados_paginados(page=page, per_page=per_page)
    total_empleados = modelo.contar_empleados()
    total_pages = (total_empleados + per_page - 1) // per_page
    
    return render_template('empleados/empleados.html', 
                           resp_empleadosBD=empleados,
                           page=page,
                           per_page=per_page,
                           total_empleados=total_empleados,
                           total_pages=total_pages)


@empleado_bp.route('/create', methods=['GET'])
def viewFormEmpleado():
    """Muestra el formulario de registro de empleados."""
    if 'conectado' not in session:
        if _is_async_request(request):
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    modelo = EmpleadoModel()
    cargos = modelo.obtener_catalogo_cargos()
    return render_template('empleados/form_empleado.html', cargos=cargos)


@empleado_bp.route('/edit/<int:id_empleado>', methods=['GET'])
def viewEditarEmpleado(id_empleado):
    """Muestra el formulario de edición de empleado."""
    if 'conectado' not in session:
        if _is_async_request(request):
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    modelo = EmpleadoModel()
    empleado = modelo.obtener_empleado_por_id(id_empleado)
    
    if not empleado:
        if _is_async_request(request):
            return jsonify({'success': False, 'message': 'El empleado no existe o fue eliminado.'}), 404
        flash('El empleado no existe o fue eliminado.', 'error')
        return redirect(url_for('empleado_bp.list_empleados'))
    
    cargos = modelo.obtener_catalogo_cargos()
    return render_template('empleados/form_empleado_update.html', empleado=empleado, cargos=cargos)


# ========== RUTAS API (POST/DELETE) - Comunicación Asíncrona ==========

@empleado_bp.route('/api/create', methods=['POST'])
def api_crear_empleado():
    """
    API para crear empleados mediante Fetch/Ajax.
    Evita recargas de página según instrucciones del profesor.
    Respuesta estándar: {success, message, redirect?, errors?}
    """
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    try:
        data = request.form
        modelo = EmpleadoModel()
        nuevo_id = modelo.registrar_empleado(data)

        if nuevo_id:
            BitacoraService.registrar_accion(
                session, 'Empleados', 'CREAR',
                f'Registró un nuevo empleado con ID: {nuevo_id}'
            )
            if is_async:
                return jsonify({
                    'success': True,
                    'message': 'Empleado registrado correctamente.',
                    'redirect': url_for('empleado_bp.list_empleados'),
                    'id': nuevo_id
                }), 200
            flash('Empleado registrado correctamente.', 'success')
            return redirect(url_for('empleado_bp.list_empleados'))
        else:
            if is_async:
                return jsonify({
                    'success': False,
                    'message': 'No se pudo guardar el empleado en la base de datos.'
                }), 500
            flash('No se pudo guardar el empleado en la base de datos.', 'error')
            return redirect(url_for('empleado_bp.viewFormEmpleado'))

    except ValueError as ve:
        # Errores de validación (Regex, cargo inválido, etc.)
        if is_async:
            return jsonify({'success': False, 'message': str(ve)}), 400
        flash(str(ve), 'error')
        return redirect(url_for('empleado_bp.viewFormEmpleado'))
    except Exception as e:
        print(f"Error en api_crear_empleado: {e}")
        if is_async:
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor.'
            }), 500
        flash('Error interno del servidor.', 'error')
        return redirect(url_for('empleado_bp.list_empleados'))


@empleado_bp.route('/api/update', methods=['POST'])
def api_actualizar_empleado():
    """
    API para actualizar empleados mediante Fetch/Ajax.
    Respuesta estándar: {success, message, redirect?, errors?}
    """
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    try:
        data = request.form
        modelo = EmpleadoModel()
        
        # Validación de existencia en tiempo real
        id_empleado = int(data.get('id_empleado'))
        if not modelo.validar_empleado_activo(id_empleado):
            if is_async:
                return jsonify({
                    'success': False,
                    'message': 'El empleado no existe o fue eliminado.'
                }), 404
            flash('El empleado no existe o fue eliminado.', 'error')
            return redirect(url_for('empleado_bp.list_empleados'))
        
        exito = modelo.actualizar_empleado(data)

        if exito:
            BitacoraService.registrar_accion(
                session, 'Empleados', 'EDITAR',
                f'Actualizó el empleado ID: {id_empleado}'
            )
            if is_async:
                return jsonify({
                    'success': True,
                    'message': 'Empleado actualizado correctamente.',
                    'redirect': url_for('empleado_bp.list_empleados')
                }), 200
            flash('Empleado actualizado correctamente.', 'success')
            return redirect(url_for('empleado_bp.list_empleados'))
        else:
            if is_async:
                return jsonify({
                    'success': False,
                    'message': 'No se pudo actualizar el empleado.'
                }), 500
            flash('No se pudo actualizar el empleado.', 'error')
            return redirect(url_for('empleado_bp.viewEditarEmpleado', id_empleado=id_empleado))

    except ValueError as ve:
        if is_async:
            return jsonify({'success': False, 'message': str(ve)}), 400
        flash(str(ve), 'error')
        return redirect(url_for('empleado_bp.viewEditarEmpleado', id_empleado=id_empleado))
    except Exception as e:
        print(f"Error en api_actualizar_empleado: {e}")
        if is_async:
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor.'
            }), 500
        flash('Error interno del servidor.', 'error')
        return redirect(url_for('empleado_bp.list_empleados'))


@empleado_bp.route('/api/listar-json', methods=['GET'])
def api_listar_empleados_json():
    """
    API para obtener el listado de empleados en JSON.
    Permite repintar la tabla del dashboard sin recargar la pagina.
    """
    if 'conectado' not in session:
        return jsonify({'success': False, 'message': 'No autorizado'}), 401

    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 0, type=int) or 0
        if per_page <= 0:
            per_page = 10

        modelo = EmpleadoModel()
        empleados = modelo.obtener_empleados_paginados(page=page, per_page=per_page)
        total_empleados = modelo.contar_empleados()
        total_pages = (total_empleados + per_page - 1) // per_page

        return jsonify({
            'success': True,
            'empleados': empleados,
            'page': page,
            'per_page': per_page,
            'total_empleados': total_empleados,
            'total_pages': total_pages
        })
    except Exception as e:
        print(f"Error en api_listar_empleados_json: {e}")
        return jsonify({'success': False, 'message': 'Error interno del servidor.'}), 500


@empleado_bp.route('/api/<int:id_empleado>', methods=['GET'])
def api_detalle_empleado(id_empleado):
    """
    API para consultar el detalle de un empleado (botón Ver).
    """
    if 'conectado' not in session:
        return jsonify({'success': False, 'message': 'No autorizado'}), 401

    try:
        modelo = EmpleadoModel()
        empleado = modelo.obtener_empleado_por_id(id_empleado)
        if not empleado:
            return jsonify({'success': False, 'message': 'El empleado no existe.'}), 404
        return jsonify({'success': True, 'empleado': empleado})
    except Exception as e:
        print(f"Error en api_detalle_empleado: {e}")
        return jsonify({'success': False, 'message': 'Error interno del servidor.'}), 500


@empleado_bp.route('/api/validar/<int:id_empleado>', methods=['GET'])
def api_validar_empleado(id_empleado):
    """
    API para validar existencia de empleado en tiempo real.
    Usado por eventos 'change' en selectores (Ajax).
    """
    modelo = EmpleadoModel()
    existe = modelo.validar_empleado_activo(id_empleado)
    return jsonify({'existe': existe, 'id': id_empleado})


@empleado_bp.route('/api/por-cargo/<string:cargo>', methods=['GET'])
def api_empleados_por_cargo(cargo):
    """
    API para obtener empleados filtrados por cargo.
    Usado por otros módulos (inspecciones, proyectos, etc.)
    """
    if 'conectado' not in session:
        return jsonify({'success': False, 'message': 'No autorizado'}), 401
    
    modelo = EmpleadoModel()
    empleados = modelo.obtener_empleados_por_cargo(cargo)
    return jsonify({'success': True, 'empleados': empleados})


@empleado_bp.route('/delete/<int:id_empleado>', methods=['GET', 'POST'])
def eliminar_empleado(id_empleado):
    """
    Ruta para borrado lógico de empleados.
    Cambia el estado a 0 sin eliminar físicamente.
    Soporta respuesta dual: JSON para async, flash+redirect para tradicional.
    """
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    try:
        modelo = EmpleadoModel()
        
        if modelo.eliminar_empleado_logico(id_empleado):
            BitacoraService.registrar_accion(
                session, 'Empleados', 'ELIMINAR',
                f'Desactivó el empleado ID: {id_empleado}'
            )
            if is_async:
                return jsonify({
                    'success': True,
                    'message': 'Empleado desactivado correctamente (Borrado Lógico).',
                    'redirect': url_for('empleado_bp.list_empleados')
                }), 200
            flash('Empleado desactivado correctamente (Borrado Lógico).', 'success')
        else:
            if is_async:
                return jsonify({'success': False, 'message': 'No se pudo desactivar el empleado.'}), 500
            flash('No se pudo desactivar el empleado.', 'error')
            
    except ValueError as ve:
        if is_async:
            return jsonify({'success': False, 'message': str(ve)}), 400
        flash(str(ve), 'error')
    except Exception as e:
        print(f"Error al eliminar empleado: {e}")
        if is_async:
            return jsonify({'success': False, 'message': 'Error interno del servidor.'}), 500
        flash('Error interno del servidor.', 'error')
    
    return redirect(url_for('empleado_bp.list_empleados'))