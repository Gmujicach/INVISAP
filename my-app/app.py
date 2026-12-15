import sys
import pkgutil
import importlib.util

def _get_loader(name):
    if name == '__main__':
        mod = sys.modules.get('__main__')
        return getattr(mod, '__loader__', None)
    try:
        spec = importlib.util.find_spec(name)
        return spec.loader if spec else None
    except (ImportError, AttributeError, ValueError):
        return None

pkgutil.get_loader = _get_loader

from flask import Flask, session, request, redirect, url_for, jsonify, get_flashed_messages, render_template
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import timedelta
import logging
import os
import re
from services.cedula_service import formatear_cedula

# Claves de seguridad locales (reCAPTCHA + SECRET_KEY de la app)
import claveApi

# ---------------------------------------------------------------------------
# Logging estructurado — reemplaza print() en toda la app
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.WARNING,          # INFO en desarrollo, WARNING en producción
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
# Silenciar el logger de debug de BD en producción
logging.getLogger('invisap.db').setLevel(
    logging.DEBUG if os.getenv('FLASK_ENV') == 'development' else logging.WARNING
)

app = Flask(__name__, template_folder='vista', instance_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance'))
application = app
app.jinja_env.filters['cedula'] = formatear_cedula
app.config.update(
    RECAPTCHA_SITE_KEY=claveApi.RECAPTCHA_SITE_KEY,
    # ── Seguridad de cookies ────────────────────────────────────────────────
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.getenv('SESSION_COOKIE_SECURE', '').lower() in {'1', 'true', 'yes'},
    SESSION_COOKIE_NAME='invisap_session',    # nombre no genérico → dificulta fingerprinting
    # ── Expiración de sesión: 8 h de inactividad ───────────────────────────
    PERMANENT_SESSION_LIFETIME=timedelta(hours=int(os.getenv('SESSION_LIFETIME_HOURS', '8'))),
    # ── Rendimiento ────────────────────────────────────────────────────────
    TEMPLATES_AUTO_RELOAD=False,
    SEND_FILE_MAX_AGE_DEFAULT=timedelta(days=7),   # cache de estáticos
    # ── JSON ───────────────────────────────────────────────────────────────
    JSON_SORT_KEYS=False,
)


@app.after_request
def responder_envios_ajax(response):
    """Convierte respuestas HTML/redirect de formularios AJAX en un contrato JSON."""
    es_envio_ajax = (
        request.method == 'POST'
        and request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        and not response.is_json
        and response.mimetype == 'text/html'
    )
    if not es_envio_ajax:
        return response

    mensajes = get_flashed_messages(with_categories=True)
    categorias_error = {'danger', 'error', 'warning'}
    hay_error = any(categoria in categorias_error for categoria, _ in mensajes)
    categorias = [categoria for categoria, _ in mensajes]
    redireccion = response.headers.get('Location')
    es_redireccion = response.status_code in {301, 302, 303, 307, 308}
    exito = response.status_code < 400 and not hay_error and (
        (es_redireccion and (not mensajes or 'success' in categorias))
        or 'success' in categorias
    )

    mensaje = mensajes[-1][1] if mensajes else (
        'La operación se completó correctamente.' if exito
        else 'No se pudo procesar el formulario. Revisa los datos e inténtalo nuevamente.'
    )

    if response.status_code in {301, 302, 303, 307, 308} and hay_error and redireccion:
        redireccion = None

    respuesta_json = jsonify({
        'success': exito,
        'message': mensaje,
        'category': categorias[-1] if categorias else ('success' if exito else 'error'),
        'redirect_url': redireccion,
    })
    respuesta_json.status_code = 200 if exito else max(response.status_code, 400)
    return respuesta_json


# ---------------------------------------------------------------------------
# Rate Limiter — protege /login contra fuerza bruta
# Límite por defecto: 200/día, 50/hora. /login tiene su propio límite estricto.
# ---------------------------------------------------------------------------
_limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=['200 per day', '50 per hour'],
    storage_uri='memory://',          # en memoria; cambiar a Redis en producción
)

# Exponer el limiter para que los blueprints puedan aplicarlo
def get_limiter():
    """Retorna el Limiter de la aplicación para usarlo en blueprints."""
    return _limiter

# Rutas protegidas por módulo. Las rutas que no aparecen aquí deben estar
# declaradas explícitamente como personales o públicas; las rutas nuevas fallan
# cerradas en proteger_modulos_por_url().
_RUTAS_POR_MODULO = {
    'solicitudes': (
        '/registrar-solicitud', '/lista-de-solicitudes', '/eliminar-solicitud',
        '/editar-solicitud', '/detalles-solicitud', '/update-solicitud',
        '/form-registrar-solicitud', '/api/solicitudes',
        '/api/obtener-solicitudes-json',
        '/api/obtener-solicitudes-pendientes-json',
    ),
    'gravedad': ('/gestionar-gravedad', '/api/gravedad'),
    'prioridad': ('/gestionar-prioridad', '/prioridad', '/api/prioridad'),
    'proyectos': (
        '/gestionar-proyectos', '/form-registrar-proyecto', '/editar-proyecto',
        '/actualizar-proyecto', '/eliminar-proyecto', '/api/proyecto',
    ),
    'obras': ('/gestionar-obras', '/form-registrar-obra', '/editar-obra', '/form-editar-obra', '/obra', '/eliminar-obra', '/api/obra'),
    'maquinaria': ('/registrar-maquinaria', '/maquinaria', '/form-registrar-maquinaria', '/editar-maquinaria', '/actualizar-maquinaria', '/eliminar-maquinaria', '/api/maquinaria'),
    'contrataciones': ('/contratacion', '/contrataciones', '/form-contratacion', '/registrar-contratacion', '/procesar-actualizacion', '/eliminar-contratacion', '/api/obtener-empresas-json'),
    'empresas': (
        '/registrar-empresas', '/lista-empresas', '/edi-empresas',
        '/form-registrar-empresas', '/update-empresa', '/eliminar-empresa',
        '/marcar-cumple-requisitos', '/api/empresas',
    ),
    'empleados': ('/registrar-empleado', '/empleados', '/buscando-empleado', '/editar-empleado'),
    'inspecciones': ('/inspectores', '/inspecciones'),
    'evidencias': ('/evidencias',),
    'informes': ('/inf_avance_obra',),
    'publicaciones': ('/registrar-publicaciones', '/lista-publicaciones', '/editar-publicacion', '/eliminar-publicacion', '/form-registrar-publicacion', '/actualizar-publicacion', '/detalles-publicacion', '/api/publicaciones'),
    'reportes': ('/reportes', '/api/dashboard'),
    'usuarios': ('/users', '/api/users'),
    'roles_permisos': ('/gestionar-permisos', '/api/seguridad'),
    'respaldos': ('/administrar-respaldos', '/respaldos'),
    'bitacora': ('/bitacora', '/api/obtener-bitacora-json'),
    'manual': ('/manual-sistema', '/api/manual-sistema/pdf'),
}


def _modulo_de_ruta(path):
    """Obtiene el módulo por prefijo, priorizando el prefijo más específico."""
    coincidencias = [
        (modulo, prefijo)
        for modulo, prefijos in _RUTAS_POR_MODULO.items()
        for prefijo in prefijos
        if path == prefijo or path.startswith(prefijo.rstrip('/') + '/')
    ]
    return max(coincidencias, key=lambda item: len(item[1]))[0] if coincidencias else None


_MODULO_POR_BLUEPRINT = {
    'user_bp': 'usuarios',
    'empleado_bp': 'empleados',
    'empresa_bp': 'empresas',
    'obra_bp': 'obras',
    'inspeccion_bp': 'inspecciones',
    'evidencia_bp': 'evidencias',
    'informe_avance_bp': 'informes',
    'reporte_excel_bp': 'reportes',
    'reporte_pdf_bp': 'reportes',
    'reporte_estadistico_bp': 'reportes',
    'contrataciones_bp': 'contrataciones',
    'respaldo_bp': 'respaldos',
}


def _modulo_de_peticion(path, endpoint):
    modulo = _modulo_de_ruta(path) or next(
        (modulo for blueprint, modulo in _MODULO_POR_BLUEPRINT.items()
         if endpoint and endpoint.startswith(f'{blueprint}.')),
        None
    )
    if modulo:
        return modulo

    if endpoint == 'home_bp.api_validar_existencia':
        return None

    if endpoint == 'login_bp.inicio' or path == '/':
        return 'dashboard'

    return None


_ACCIONES_POR_ENDPOINT = {
    'contrataciones_bp.eliminar_contratacion': {'GET': 'eliminar', 'POST': 'eliminar'},
    'contrataciones_bp.vista_editar': {'GET': 'editar'},
    'contrataciones_bp.procesar_actualizacion': {'POST': 'editar'},
    'contrataciones_bp.procesar_registro': {'POST': 'crear'},
    'contrataciones_bp.viewFormContratacion': {'GET': 'crear'},
    'empleado_bp.api_actualizar_empleado': {'POST': 'editar'},
    'empleado_bp.api_crear_empleado': {'POST': 'crear'},
    'empleado_bp.eliminar_empleado': {'GET': 'eliminar', 'POST': 'eliminar'},
    'empleado_bp.viewEditarEmpleado': {'GET': 'editar'},
    'empleado_bp.viewFormEmpleado': {'GET': 'crear'},
    'evidencia_bp.api_actualizar_evidencia': {'POST': 'editar'},
    'evidencia_bp.api_subir_evidencias': {'POST': 'crear'},
    'evidencia_bp.eliminar_evidencia': {'GET': 'eliminar'},
    'evidencia_bp.show_modificar_evidencia': {'GET': 'editar'},
    'evidencia_bp.show_registrar_evidencia': {'GET': 'crear'},
    'eliminar_solicitud_route': {'GET': 'eliminar'},
    'eliminar_empresa': {'GET': 'eliminar', 'POST': 'eliminar'},
    'viewEditarEmpresa': {'GET': 'editar'},
    'viewEditarEmpleado': {'GET': 'editar'},
    'viewFormRegistrarEmpleados': {'GET': 'crear'},
    'home_bp.viewEditarMaquinaria': {'GET': 'editar'},
    'home_bp.viewEditarPrioridad': {'GET': 'editar'},
    'home_bp.viewEditarProyecto': {'GET': 'editar'},
    'home_bp.viewEditarPublicacion': {'GET': 'editar'},
    'home_bp.viewEditarSolicitud': {'GET': 'editar'},
    'home_bp.viewFormEmpresa': {'GET': 'crear'},
    'home_bp.viewFormPublicaciones': {'GET': 'crear'},
    'home_bp.viewFormSolicitud': {'GET': 'crear'},
    'home_bp.api_actualizar_estatus_solicitud': {'POST': 'editar'},
    'home_bp.api_actualizar_gravedad': {'POST': 'editar', 'PUT': 'editar'},
    'home_bp.api_actualizar_modulo': {'POST': 'editar', 'PUT': 'editar'},
    'home_bp.api_actualizar_prioridad': {'POST': 'editar', 'PUT': 'editar'},
    'home_bp.api_actualizar_rol': {'POST': 'editar', 'PUT': 'editar'},
    'home_bp.api_actualizar_solicitud': {'POST': 'editar', 'PUT': 'editar'},
    'home_bp.api_clasificar_ia': {'POST': 'editar'},
    'home_bp.api_clasificar_nueva': {'POST': 'editar'},
    'home_bp.api_crear_maquinaria': {'POST': 'crear'},
    'home_bp.api_crear_publicacion': {'POST': 'crear'},
    'home_bp.api_crear_solicitud': {'POST': 'crear'},
    'home_bp.api_detalles_informes': {'POST': 'ver'},
    'home_bp.api_eliminar_gravedad': {'DELETE': 'eliminar', 'POST': 'eliminar'},
    'home_bp.api_eliminar_maquinaria': {'DELETE': 'eliminar'},
    'home_bp.api_eliminar_modulo': {'DELETE': 'eliminar', 'POST': 'eliminar'},
    'home_bp.api_eliminar_prioridad': {'DELETE': 'eliminar', 'POST': 'eliminar'},
    'home_bp.api_eliminar_publicacion': {'DELETE': 'eliminar'},
    'home_bp.api_eliminar_rol': {'DELETE': 'eliminar', 'POST': 'eliminar'},
    'home_bp.api_eliminar_solicitud': {'DELETE': 'eliminar'},
    'home_bp.api_guardar_permisos_rol': {'POST': 'editar'},
    'home_bp.api_guardar_permisos_usuario': {'POST': 'editar'},
    'home_bp.api_procesar_pendientes_batch': {'POST': 'editar'},
    'home_bp.api_procesar_todas_batch': {'POST': 'editar'},
    'home_bp.api_registrar_gravedad': {'POST': 'crear'},
    'home_bp.api_registrar_modulo': {'POST': 'crear'},
    'home_bp.api_registrar_rol': {'POST': 'crear'},
    'home_bp.api_restaurar_maquinaria': {'POST': 'editar'},
    'home_bp.formActualizarMaquinaria': {'POST': 'editar'},
    'home_bp.formActualizarProyecto': {'POST': 'editar'},
    'home_bp.formActualizarPublicacion': {'POST': 'editar'},
    'home_bp.formRegistrarMaquinaria': {'POST': 'crear'},
    'home_bp.formRegistrarProyecto': {'POST': 'crear'},
    'home_bp.formRegistrarPublicacion': {'POST': 'crear'},
    'home_bp.formSolicitud': {'POST': 'crear'},
    'home_bp.eliminarMaquinaria': {'GET': 'eliminar'},
    'home_bp.eliminarProyecto': {'GET': 'eliminar'},
    'home_bp.eliminarPublicacion': {'GET': 'eliminar'},
    'informe_avance_bp.api_actualizar_informe': {'POST': 'editar', 'PUT': 'editar'},
    'informe_avance_bp.api_crear_informe': {'POST': 'crear'},
    'informe_avance_bp.api_detalles_informes': {'POST': 'ver'},
    'informe_avance_bp.api_eliminar_informe': {'DELETE': 'eliminar'},
    'informe_avance_bp.form_actualizar_informe': {'POST': 'editar'},
    'informe_avance_bp.form_registrar_informe': {'POST': 'crear'},
    'informe_avance_bp.editar_informe': {'GET': 'editar'},
    'informe_avance_bp.eliminar_informe_get': {'GET': 'eliminar'},
    'inspeccion_bp.api_actualizar_inspeccion': {'POST': 'editar'},
    'inspeccion_bp.api_crear_inspeccion': {'POST': 'crear'},
    'inspeccion_bp.eliminar_inspeccion': {'GET': 'eliminar'},
    'inspeccion_bp.view_editar_inspeccion': {'GET': 'editar'},
    'inspeccion_bp.view_form_inspeccion': {'GET': 'crear'},
    'marcar_cumple_requisitos': {'POST': 'editar'},
    'obra_bp.actualizar_obra': {'POST': 'editar'},
    'obra_bp.actualizar_obra_form': {'POST': 'editar'},
    'obra_bp.editar_obra': {'GET': 'editar'},
    'obra_bp.eliminar_obra': {'GET': 'eliminar', 'POST': 'eliminar'},
    'obra_bp.registrar_obra': {'POST': 'crear'},
    'obra_bp.vista_editar_obra': {'GET': 'editar'},
    'procesar_registro': {'POST': 'crear'},
    'reporte_estadistico_bp.generarReporteEstadistico': {'POST': 'crear'},
    'reporte_excel_bp.generarReporteExcel': {'POST': 'crear'},
    'reporte_pdf_bp.generarReportePDF': {'POST': 'crear'},
    'respaldo_bp.exportar_respaldo': {'POST': 'crear'},
    'respaldo_bp.importar_respaldo': {'POST': 'editar'},
    'update_empresa': {'POST': 'editar'},
    'update_solicitud': {'POST': 'editar'},
    'user_bp.api_eliminar_usuario': {'DELETE': 'eliminar'},
    'user_bp.delete_user': {'GET': 'eliminar'},
    'user_bp.register_user': {'POST': 'crear'},
    'user_bp.show_register_form': {'GET': 'crear'},
    'user_bp.show_edit_form': {'GET': 'editar'},
    'user_bp.update_user': {'POST': 'editar'},
    'user_bp.verify_password': {'POST': 'ver'},
    'viewEditarSolicitud': {'GET': 'editar'},
    'viewBuscarEmpleadoBD': {'POST': 'ver'},
}

_MODULOS_POR_TABLA_EXISTENCIA = {
    'contratacion': ('obras',),
    'obra': ('inspecciones',),
    'proyecto': ('obras',),
    'empleados': ('proyectos', 'inspecciones'),
    'maquinaria': ('proyectos',),
    'informe_avance_obra': ('informes', 'publicaciones'),
    'empresa': ('obras', 'contrataciones'),
}

_MODULOS_ADICIONALES_POR_ENDPOINT = {
    'api_dashboard_grafico_tipos': ('solicitudes',),
    'api_dashboard_grafico_estatus': ('solicitudes',),
    'api_dashboard_grafico_parroquias': ('solicitudes',),
}

_ENDPOINTS_SIN_MODULO = {
    'login_bp.inicio',
    'login_bp.loginCliente',
    'login_bp.logout',
    'login_bp.sobre_nosotros',
    'login_bp.cpanelRegisterUser',
    'login_bp.cpanelRecoveryPassUser',
    'login_bp.cpanelResgisterUserBD',
    'login_bp.enviarOTP',
    'login_bp.restablecerClave',
    'login_bp.verificarOTP',
    'login_bp.perfil',
    'login_bp.actualizarPerfil',
    'login_bp.actualizarPerfilAjax',
    'login_bp.actualizarClavePerfilAjax',
    'notificacion_bp.lista',
    'notificacion_bp.marcar_leida',
    'notificacion_bp.marcar_todas',
    'notificacion_bp.eliminar',
    'notificacion_bp.eliminar_todas',
}


_ARCHIVOS_PROTEGIDOS_POR_MODULO = {
    '/static/manuals/Manual_del_Sistema_INVILARA.pdf': 'manual',
}


def _accion_de_peticion(endpoint, method):
    """Obtiene la acción explícita de una ruta; nunca infiere POST como crear."""
    method = (method or 'GET').upper()
    if method in {'GET', 'HEAD', 'OPTIONS'}:
        return _ACCIONES_POR_ENDPOINT.get(endpoint, {}).get(method, 'ver')
    if method in {'PUT', 'PATCH'}:
        return _ACCIONES_POR_ENDPOINT.get(endpoint, {}).get(method, 'editar')
    if method == 'DELETE':
        return _ACCIONES_POR_ENDPOINT.get(endpoint, {}).get(method, 'eliminar')
    return _ACCIONES_POR_ENDPOINT.get(endpoint, {}).get(method)


def _respuesta_denegada(es_api, mensaje, codigo=403):
    if es_api or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return {'success': False, 'message': mensaje}, codigo
    return render_template('errors/acceso_denegado.html', mensaje=mensaje), codigo


_POLITICAS_RUTAS_FRONTEND = None


def _patron_ruta_frontend(regla):
    partes = []
    inicio = 0
    for coincidencia in re.finditer(r'<([^<>]+)>', regla.rule):
        partes.append(re.escape(regla.rule[inicio:coincidencia.start()]))
        variable = coincidencia.group(1).rsplit(':', 1)[-1]
        convertidor = regla._converters.get(variable)
        expresion = convertidor.regex if convertidor else r'[^/]+'
        partes.append(f'(?:{expresion})')
        inicio = coincidencia.end()
    partes.append(re.escape(regla.rule[inicio:]))
    return '^' + ''.join(partes) + '$'


def _politicas_rutas_para_interfaz():
    global _POLITICAS_RUTAS_FRONTEND
    if _POLITICAS_RUTAS_FRONTEND is not None:
        return _POLITICAS_RUTAS_FRONTEND

    politicas_por_ruta = {}
    metodos_http = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}
    for regla in app.url_map.iter_rules():
        if regla.endpoint == 'static':
            continue
        modulo = _modulo_de_peticion(regla.rule, regla.endpoint)
        if not modulo or modulo == 'dashboard':
            continue
        modulos = [modulo]
        modulos.extend(_MODULOS_ADICIONALES_POR_ENDPOINT.get(regla.endpoint, ()))
        patron = _patron_ruta_frontend(regla)
        clave = (patron, tuple(modulos))
        politica = politicas_por_ruta.setdefault(clave, {
            'pattern': patron,
            'modules': modulos,
            'actions': {},
        })
        for metodo in regla.methods & metodos_http:
            politica['actions'].setdefault(
                metodo, _accion_de_peticion(regla.endpoint, metodo)
            )

    politicas = list(politicas_por_ruta.values())
    politicas.sort(key=lambda politica: len(politica['pattern']), reverse=True)
    _POLITICAS_RUTAS_FRONTEND = politicas
    return politicas


def _permisos_efectivos_para_interfaz():
    if 'conectado' not in session:
        return {}

    acciones = ('ver', 'crear', 'editar', 'eliminar')
    if session.get('rol') == 'Super Usuario':
        return {
            modulo: {accion: True for accion in acciones}
            for modulo in _RUTAS_POR_MODULO
        }

    try:
        from models.model_seguridad import RolPermisoModel
        filas = RolPermisoModel().obtener_permisos_efectivos(
            session.get('rol', 'Usuario'),
            session.get('id') or session.get('id_usuarios'),
        )
        return {
            fila['nombre']: {
                accion: bool(fila.get(f'puede_{accion}'))
                for accion in acciones
            }
            for fila in filas
        }
    except Exception:
        logging.getLogger('invisap.rbac').exception(
            'No se pudieron cargar los permisos para los controles de interfaz.'
        )
        return {}


@app.before_request
def proteger_modulos_por_url():
    """Valida permisos de módulo y acción también para rutas directas y APIs."""
    endpoint = request.endpoint
    ruta_manual_estatica = request.path in _ARCHIVOS_PROTEGIDOS_POR_MODULO
    ruta_manual = endpoint in {'manual_sistema', 'manual_sistema_pdf'}

    if endpoint == 'static' and request.path.startswith('/static/respaldos_bd/'):
        return '', 404
    if endpoint == 'static' and not ruta_manual_estatica:
        return None
    if endpoint is None:
        return None

    if 'conectado' not in session:
        if not ruta_manual_estatica and not ruta_manual:
            return None
        if request.path.startswith('/api/'):
            return _respuesta_denegada(True, 'Debes iniciar sesión.', 401)
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    if endpoint in _ENDPOINTS_SIN_MODULO and not ruta_manual_estatica:
        return None

    if ruta_manual_estatica:
        modulos_requeridos = (_ARCHIVOS_PROTEGIDOS_POR_MODULO[request.path],)
    elif endpoint == 'home_bp.api_validar_existencia':
        modulos_requeridos = _MODULOS_POR_TABLA_EXISTENCIA.get(
            request.args.get('tabla', '').strip(), ()
        )
        if not modulos_requeridos:
            return _respuesta_denegada(True, 'Tabla no autorizada para validar.', 403)
    else:
        modulo = _modulo_de_peticion(request.path, endpoint)
        if modulo == 'dashboard':
            modulos_requeridos = ('reportes', 'solicitudes')
        elif modulo:
            modulos_requeridos = (modulo,)
        else:
            return _respuesta_denegada(
                request.path.startswith('/api/'),
                'La ruta no tiene una política de acceso configurada.',
                403,
            )
        modulos_requeridos += _MODULOS_ADICIONALES_POR_ENDPOINT.get(endpoint, ())

    es_api = request.path.startswith('/api/') or request.is_json

    try:
        from controllers.UserController import verificar_permiso, verificar_permiso_accion
        if endpoint == 'home_bp.api_validar_existencia':
            tiene_acceso_modulo = any(
                verificar_permiso(modulo) for modulo in modulos_requeridos
            )
        else:
            tiene_acceso_modulo = all(
                verificar_permiso(modulo) for modulo in modulos_requeridos
            )
        if not tiene_acceso_modulo:
            return _respuesta_denegada(
                es_api, 'No tienes permiso para acceder a este módulo.'
            )

        accion = _accion_de_peticion(endpoint, request.method)
        if accion is None:
            logging.getLogger('invisap.rbac').error(
                'Ruta mutante sin acción RBAC configurada: %s %s (%s)',
                request.method, request.path, endpoint,
            )
            return _respuesta_denegada(
                es_api, 'La acción no tiene una política de permisos configurada.', 403
            )
        if not all(
            verificar_permiso_accion(modulo, accion)
            for modulo in modulos_requeridos
        ):
            return _respuesta_denegada(
                es_api, f'No tienes permiso para {accion} en este módulo.'
            )
    except Exception:
        logging.getLogger('invisap.rbac').exception(
            'No se pudo validar el permiso para %s %s (%s)',
            request.method, request.path, endpoint,
        )
        return _respuesta_denegada(
            es_api, 'No se pudo validar el permiso. Inténtalo más tarde.', 503
        )
    return None

# Clave de sesión de la aplicación.
app.secret_key = claveApi.SECRET_KEY

# ============================================
# CONFIGURACIÓN DE FLASK-MAIL (Sin usar ninguna CDN como nos pidieron)
# 
# ============================================
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False

# IMPORTANTE MUCHACHOS: Hay que usar variables de entorno o configuración segura
# Para Gmail, necesitas una "Contraseña de aplicación"
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'tu-correo@gmail.com')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'tu-contraseña-de-aplicacion')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME', 'tu-correo@gmail.com')

# Inicializar Flask-Mail
mail = Mail(app)

# Import routers to register routes and blueprints on app startup
from routers.router_login import *
from routers.router_home import *
from routers.router_respaldo import *
from routers.router_page_not_found import *

# Registrar blueprints
app.register_blueprint(login_bp)
app.register_blueprint(respaldo_bp)

# La campana consulta esta ruta cada 30 segundos; limita por usuario para que
# la cuota global por IP no bloquee el refresco automático normal.
def _notificaciones_rate_limit_key():
    usuario_id = session.get('id') or session.get('id_usuarios')
    return f'usuario:{usuario_id}' if usuario_id else get_remote_address()


_lista_notificaciones = app.view_functions['notificacion_bp.lista']
app.view_functions['notificacion_bp.lista'] = _limiter.limit(
    '180 per hour',
    key_func=_notificaciones_rate_limit_key,
    override_defaults=True,
)(_lista_notificaciones)

try:
    from models.model_seguridad import asegurar_tabla_permisos_usuario
    asegurar_tabla_permisos_usuario()
except Exception as e:
    logging.getLogger('invisap.app').warning('No se pudo actualizar el esquema de permisos: %s', e)

try:
    from models.model_obra import asegurar_tabla_obra
    asegurar_tabla_obra()
except Exception as e:
    logging.getLogger('invisap.app').warning('No se pudo asegurar tabla obra: %s', e)

# ============================================
# Notificaciones de cercanía de fecha de culminación (al iniciar la app)
# ============================================
try:
    from services.notificacion_vencimiento_service import notificar_obras_por_vencer
    notificar_obras_por_vencer(dias_ventana=7)
except Exception as e:
    logging.getLogger('invisap.app').warning('No se pudieron generar notificaciones de vencimiento: %s', e)

# ============================================
# datos del perfil del usuario
# Inyecta el avatar y el nombre en TODAS las plantillas (usa cache de sesión)
# ============================================
@app.context_processor
def inject_perfil_usuario():
    datos = {
        'perfil_avatar': 'assets/img/avatars/1.png',
        'perfil_nombre': session.get('name_surname', 'Usuario'),
        'perfil_correo': session.get('email_user', ''),
        'usuario_logueado_id': session.get('id') or session.get('id_usuarios')
    }
    perfil_cache = session.get('perfil_cache')
    if perfil_cache:
        datos['perfil_avatar'] = perfil_cache.get('avatar') or datos['perfil_avatar']
        datos['perfil_nombre'] = perfil_cache.get('nombre') or datos['perfil_nombre']
        datos['perfil_correo'] = perfil_cache.get('correo') or datos['perfil_correo']
        datos['usuario_logueado_id'] = perfil_cache.get('id_usuarios') or datos['usuario_logueado_id']
    return dict(perfil=datos)


# ============================================
# Permisos por rol del usuario
# Inyecta en TODAS las plantillas la función tiene_permiso(modulo)
# y el rol/permisos del usuario autenticado (usa cache de sesión)
# ============================================
@app.context_processor
def inject_permisos_usuario():
    from controllers.UserController import verificar_permiso, verificar_permiso_accion
    from flask import g
    rol = session.get('rol', 'Usuario')
    permisos_cache = session.get('permisos_cache', [])
    if not hasattr(g, '_permisos_cache'):
        g._permisos_cache = set(permisos_cache)
    return {
        'tiene_permiso': verificar_permiso,
        'tiene_permiso_accion': verificar_permiso_accion,
        'rol_usuario': rol,
        'permisos_usuario': list(g._permisos_cache),
        'permisos_acciones_usuario': _permisos_efectivos_para_interfaz(),
        'modulo_actual': _modulo_de_peticion(request.path, request.endpoint),
        'politicas_rutas_rbac': _politicas_rutas_para_interfaz(),
    }


# ============================================
# Conteo de notificaciones no leídas (badge del campanita)
# Usa cache simple en sesión (TTL 30s) para evitar query en cada request
# ============================================
@app.context_processor
def inject_notificaciones():
    from models.model_notificacion import NotificacionModel
    import time
    if 'conectado' in session:
        now = time.time()
        cache = session.get('notif_cache', {})
        # Cache válido por 30 segundos
        if cache.get('timestamp', 0) + 30 > now and 'count' in cache:
            return {'notificaciones_no_leidas': cache['count']}
        try:
            uid = session.get('id')
            count = NotificacionModel().contar_no_leidas(uid)
            session['notif_cache'] = {'count': count, 'timestamp': now}
            return {'notificaciones_no_leidas': count}
        except Exception:
            return {'notificaciones_no_leidas': 0}
    return {'notificaciones_no_leidas': 0}


# ============================================
# Auditoría global: la bitácora registra TODAS las acciones del sistema.
# Se ejecuta en cada petición autenticada que aún no haya sido registrada
# manualmente por el controlador (evita duplicados).
# ============================================
@app.teardown_request
def auditar_todas_acciones(excepcion):
    try:
        from flask import g, request
        from services.bitacora_service import BitacoraService

        # Solo usuarios autenticados
        if 'conectado' not in session:
            return

        # Si el controlador ya registró la acción, no duplicar
        if getattr(g, 'bitacora_logged', False):
            return

        path = request.path or ''
        # Ignorar recursos estáticos, notificaciones y favicon
        if (path.startswith('/static')
                or path.startswith('/notificaciones')
                or path.startswith('/api/obtener-bitacora')
                or path in ('/favicon.ico',)):
            return

        metodo = (request.method or 'GET').upper()
        if metodo in ('HEAD', 'OPTIONS'):
            return

        accion = {
            'GET': 'VER',
            'POST': 'CREAR',
            'PUT': 'EDITAR',
            'PATCH': 'EDITAR',
            'DELETE': 'ELIMINAR'
        }.get(metodo, metodo)

        modulo = BitacoraService.mapear_modulo(request.endpoint, path)
        descripcion = f'{metodo} {path}'

        BitacoraService.registrar_accion(session, modulo, accion, descripcion)
    except Exception as e:
        logging.getLogger('invisap.auditoria').debug('Error en auditar_todas_acciones: %s', e)