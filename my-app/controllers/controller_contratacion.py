from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from models.model_contratacion import ContratacionModel
from services.notificacion_flujo_service import notificar_contratacion_creada

contrataciones_bp = Blueprint('contrataciones_bp', __name__)


def _is_async_request(request):
    """Detecta si la petición es asíncrona (Fetch/AJAX)."""
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json


@contrataciones_bp.route('/form-contratacion', methods=['GET'])
def viewFormContratacion():
    if 'conectado' in session:
        return render_template('contratacion/form_contratacion.html')
    if _is_async_request(request):
        return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
    return redirect(url_for('login_bp.inicio'))


@contrataciones_bp.route('/contrataciones', methods=['GET'])
def gestionar_contrataciones():
    if 'conectado' in session:
        modelo = ContratacionModel()
        lista = modelo.obtener_todas()
        return render_template('contratacion/form_contratacion.html', contrataciones=lista)
    if _is_async_request(request):
        return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
    return redirect(url_for('login_bp.inicio'))


@contrataciones_bp.route('/editar-contratacion/<int:id>', methods=['GET'])
def vista_editar(id):
    if 'conectado' in session:
        modelo = ContratacionModel()
        contratacion_data = modelo.obtener_por_id(id)
        
        if contratacion_data:
            campos_fecha = ['fecha_inicio_procedimiento', 'fecha_adjudicacion', 'fecha_registro']
            for campo in campos_fecha:
                if contratacion_data.get(campo):
                    if hasattr(contratacion_data[campo], 'strftime'):
                        contratacion_data[campo] = contratacion_data[campo].strftime('%Y-%m-%d')
                    else:
                        contratacion_data[campo] = str(contratacion_data[campo])[:10]
            
            return render_template('contratacion/form_contratacionM.html', contratacion=contratacion_data)
        
        if _is_async_request(request):
            return jsonify({'success': False, 'message': 'Contratación no encontrada o ha sido eliminada.'}), 404
        flash('Contratación no encontrada o ha sido eliminada.', 'error')
        return redirect(url_for('contrataciones_bp.gestionar_contrataciones'))
    if _is_async_request(request):
        return jsonify({'success': False, 'message': 'Sesión no válida'}), 401
    return redirect(url_for('login_bp.inicio'))


@contrataciones_bp.route('/api/obtener-empresas-json', methods=['GET'])
def obtener_empresas_json():
    if 'conectado' in session:
        modelo = ContratacionModel()
        empresas = modelo.obtener_empresas()
        return jsonify({'success': True, 'empresas': empresas})
    return jsonify({'success': False, 'message': 'Sesión no válida'}), 401


@contrataciones_bp.route('/registrar-contratacion', methods=['POST'])
def procesar_registro():
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión expirada.'}), 401
        flash('Sesión expirada.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    modelo = ContratacionModel()
    exito, mensaje = modelo.registrar(request.form)

    if exito:
        # Flujo: la contratación nueva se avisa a Obras (siguiente paso)
        notificar_contratacion_creada(request.form, session)

    if is_async:
        if exito:
            return jsonify({
                'success': True,
                'message': mensaje,
                'redirect': url_for('contrataciones_bp.gestionar_contrataciones')
            }), 200
        return jsonify({'success': False, 'message': mensaje}), 400
    
    if exito:
        flash(mensaje, 'success')
        return redirect(url_for('contrataciones_bp.gestionar_contrataciones'))
    else:
        flash(mensaje, 'error')
        return redirect(url_for('contrataciones_bp.viewFormContratacion'))


@contrataciones_bp.route('/procesar-actualizacion', methods=['POST'])
def procesar_actualizacion():
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión expirada.'}), 401
        flash('Sesión expirada.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    modelo = ContratacionModel()
    exito, mensaje = modelo.actualizar(request.form) 
    
    if is_async:
        if exito:
            return jsonify({
                'success': True,
                'message': mensaje,
                'redirect': url_for('contrataciones_bp.gestionar_contrataciones')
            }), 200
        return jsonify({'success': False, 'message': mensaje}), 400
    
    if exito:
        flash(mensaje, 'success')
        return redirect(url_for('contrataciones_bp.gestionar_contrataciones'))
    else:
        flash(mensaje, 'error')
        return redirect(url_for('contrataciones_bp.vista_editar', id=request.form.get('id_contratacion')))


@contrataciones_bp.route('/eliminar-contratacion/<int:id>', methods=['POST', 'GET'])
def eliminar_contratacion(id):
    is_async = _is_async_request(request)
    
    if 'conectado' not in session:
        if is_async:
            return jsonify({'success': False, 'message': 'Sesión expirada.'}), 401
        flash('Sesión expirada.', 'error')
        return redirect(url_for('login_bp.inicio'))
    
    modelo = ContratacionModel()
    if modelo.eliminar(id):
        if is_async:
            return jsonify({
                'success': True,
                'message': 'Contratación eliminada correctamente.',
                'redirect': url_for('contrataciones_bp.gestionar_contrataciones')
            }), 200
        flash('Contratación eliminada correctamente.', 'success')
    else:
        if is_async:
            return jsonify({'success': False, 'message': 'Error al intentar eliminar el registro.'}), 500
        flash('Error al intentar eliminar el registro.', 'error')
    
    return redirect(url_for('contrataciones_bp.gestionar_contrataciones'))