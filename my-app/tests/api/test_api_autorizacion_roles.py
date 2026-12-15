import re

from flask import session

from app import (
    _ENDPOINTS_SIN_MODULO,
    _accion_de_peticion,
    _modulo_de_peticion,
    _politicas_rutas_para_interfaz,
    app as flask_app,
)
from controllers import UserController, controller_empresa
from models.model_seguridad import ModuloModel, RolModel, RolPermisoModel
from routers import router_home


_ACCESOS = {
    'Operador Solicitudes': {
        'solicitudes': {'ver': 1, 'crear': 1},
        'manual': {'ver': 1},
    },
    'Solo Lectura': {
        'solicitudes': {'ver': 1},
        'evidencias': {'ver': 1},
    },
    'Solo Lectura Solicitudes': {'solicitudes': {'ver': 1}},
    'Solo Manual': {'manual': {'ver': 1}},
    'Solo Reportes': {'reportes': {'ver': 1}},
    'Solo Empresas': {'empresas': {'ver': 1}},
    'Operador Completo': {
        'solicitudes': {'ver': 1, 'crear': 1, 'editar': 1, 'eliminar': 1},
        'manual': {'ver': 1},
    },
}


def _activar_permisos_de_prueba(monkeypatch, accesos=None):
    accesos = accesos or _ACCESOS
    monkeypatch.setattr(ModuloModel, 'consultar_activos', lambda self: [])
    monkeypatch.setattr(
        RolPermisoModel,
        'obtener_nombres_modulos_por_rol',
        lambda self, rol: [
            modulo for modulo, acciones in accesos.get(rol, {}).items()
            if acciones.get('ver')
        ],
    )
    monkeypatch.setattr(
        RolPermisoModel, 'obtener_permisos_usuario', lambda self, user_id: []
    )

    def obtener_permisos_efectivos(self, rol, user_id):
        return [
            {
                'nombre': modulo,
                **{
                    f'puede_{accion}': int(bool(acciones.get(accion)))
                    for accion in ('ver', 'crear', 'editar', 'eliminar')
                },
            }
            for modulo, acciones in accesos.get(rol, {}).items()
        ]

    monkeypatch.setattr(
        RolPermisoModel, 'obtener_permisos_efectivos', obtener_permisos_efectivos
    )

    def obtener_permiso(self, rol, user_id, modulo):
        acciones = accesos.get(rol, {}).get(modulo, {})
        return {
            f'puede_{accion}': int(bool(acciones.get(accion)))
            for accion in ('ver', 'crear', 'editar', 'eliminar')
        }

    monkeypatch.setattr(RolPermisoModel, 'obtener_permiso', obtener_permiso)


def _iniciar_sesion(client, rol):
    with client.session_transaction() as datos:
        datos['conectado'] = True
        datos['id'] = 92001
        datos['rol'] = rol
        datos['name_surname'] = 'Usuario RBAC de prueba'


def test_rutas_de_modulos_y_acciones_tienen_politica_explicita():
    excepciones_dinamicas = {'home_bp.api_validar_existencia'}

    for regla in flask_app.url_map.iter_rules():
        if regla.endpoint == 'static':
            continue
        if regla.endpoint in _ENDPOINTS_SIN_MODULO:
            continue
        if regla.endpoint in excepciones_dinamicas:
            continue

        modulo = _modulo_de_peticion(regla.rule, regla.endpoint)
        assert modulo, f'Ruta sin módulo RBAC: {regla.endpoint} {regla.rule}'

        for metodo in regla.methods - {'GET', 'HEAD', 'OPTIONS'}:
            assert _accion_de_peticion(regla.endpoint, metodo), (
                f'Ruta mutante sin acción RBAC: {metodo} {regla.endpoint} {regla.rule}'
            )


def test_rutas_legacy_de_borrado_exigen_eliminar():
    endpoints = (
        'contrataciones_bp.eliminar_contratacion',
        'eliminar_empresa',
        'empleado_bp.eliminar_empleado',
        'evidencia_bp.eliminar_evidencia',
        'eliminar_solicitud_route',
        'home_bp.eliminarMaquinaria',
        'home_bp.eliminarProyecto',
        'home_bp.eliminarPublicacion',
        'informe_avance_bp.eliminar_informe_get',
        'inspeccion_bp.eliminar_inspeccion',
        'obra_bp.eliminar_obra',
        'user_bp.delete_user',
    )
    for endpoint in endpoints:
        assert _accion_de_peticion(endpoint, 'GET') == 'eliminar'


def test_vistas_de_creacion_y_edicion_exigen_su_accion():
    assert _accion_de_peticion('user_bp.show_register_form', 'GET') == 'crear'
    assert _accion_de_peticion('user_bp.show_edit_form', 'GET') == 'editar'
    assert _accion_de_peticion('viewEditarSolicitud', 'GET') == 'editar'


def test_generacion_de_reportes_exige_permiso_de_crear():
    assert _accion_de_peticion('reporte_excel_bp.generarReporteExcel', 'POST') == 'crear'
    assert _accion_de_peticion('reporte_pdf_bp.generarReportePDF', 'POST') == 'crear'
    assert _accion_de_peticion('reporte_estadistico_bp.generarReporteEstadistico', 'POST') == 'crear'


def test_perfil_solo_lectura_no_abre_formularios_de_usuario(client, monkeypatch):
    accesos = {'Solo Lectura Usuarios': {'usuarios': {'ver': 1}}}
    _activar_permisos_de_prueba(monkeypatch, accesos)
    _iniciar_sesion(client, 'Solo Lectura Usuarios')

    registro = client.get('/users/register')
    edicion = client.get('/users/edit/7')
    guardado_ajax = client.post(
        '/users/update',
        data={},
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert registro.status_code == 403
    assert edicion.status_code == 403
    assert b'Acceso denegado' in registro.data
    assert b'Acceso denegado' in edicion.data
    assert guardado_ajax.status_code == 403
    assert guardado_ajax.get_json()['success'] is False
    assert 'permiso' in guardado_ajax.get_json()['message'].lower()


def test_politicas_frontend_resuelven_rutas_dinamicas_de_solicitudes():
    politica = next(
        politica for politica in _politicas_rutas_para_interfaz()
        if politica['actions'].get('POST')
        and re.match(politica['pattern'], '/api/solicitudes/7/actualizar-estatus')
    )

    assert politica['modules'] == ['solicitudes']
    assert politica['actions']['POST'] == 'editar'


def test_usuario_limitado_solo_lista_solicitudes_y_no_abre_otros_modulos(
    client, monkeypatch
):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Operador Solicitudes')
    solicitudes = [{'id_solicitudes': 1, 'problematica': 'Prueba aislada'}]
    monkeypatch.setattr(router_home, 'obtener_solicitudes', lambda: solicitudes)

    respuesta = client.get('/api/obtener-solicitudes-json')
    assert respuesta.status_code == 200
    assert respuesta.get_json() == solicitudes

    for ruta in (
        '/api/obtener-bitacora-json',
        '/api/empresas/TEST-RIF',
        '/api/seguridad/roles/listar',
        '/administrar-respaldos',
    ):
        respuesta_denegada = client.get(ruta)
        assert respuesta_denegada.status_code == 403, ruta


def test_usuario_sin_permiso_de_solicitudes_no_consulta_su_api(client, monkeypatch):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Manual')
    llamada = []
    monkeypatch.setattr(
        router_home, 'obtener_solicitudes', lambda: llamada.append(True) or []
    )

    respuesta = client.get('/api/obtener-solicitudes-json')

    assert respuesta.status_code == 403
    assert llamada == []


def test_rol_de_empresas_accede_a_su_api_pero_no_a_solicitudes(
    client, monkeypatch
):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Empresas')
    monkeypatch.setattr(
        controller_empresa,
        'obtener_empresa_por_rif',
        lambda rif: {'rif': rif, 'nombre': 'Empresa de prueba'},
    )

    empresa = client.get('/api/empresas/J-TEST')
    solicitudes = client.get('/api/obtener-solicitudes-json')

    assert empresa.status_code == 200
    assert empresa.get_json()['empresa']['nombre'] == 'Empresa de prueba'
    assert solicitudes.status_code == 403


def test_dashboard_no_expone_datos_de_solicitudes_a_rol_solo_reportes(
    client, monkeypatch
):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Reportes')

    respuesta = client.get('/api/dashboard/grafico-tipos')

    assert respuesta.status_code == 403


def test_solo_lectura_ve_lista_pero_no_formulario_de_creacion(
    client, monkeypatch
):
    from models.model_solicitudes import SolicitudModel

    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Lectura Solicitudes')
    monkeypatch.setattr(
        router_home,
        'obtener_solicitudes',
        lambda: [{
            'id_solicitud': 7,
            'id_solicitudes': 7,
            'nombre_solicitante': 'Prueba',
            'cedula_persona': '12345678',
            'tipo_solicitud': 'Particular',
            'estatus_solicitud': 'Pendiente',
            'problematica': 'Solicitud de prueba',
            'fecha_formateada': '2026-01-01',
            'fecha': '2026-01-01',
        }],
    )
    monkeypatch.setattr(SolicitudModel, 'obtener_estadisticas', lambda self: {})

    lista = client.get('/lista-de-solicitudes')
    formulario = client.get('/registrar-solicitud')
    url_edicion = client.get('/editar-solicitud/7')

    assert lista.status_code == 200
    assert b'href="/lista-de-solicitudes"' in lista.data
    assert b'href="/registrar-solicitud"' not in lista.data
    assert b'href="/users"' not in lista.data
    assert b'href="/gestionar-permisos"' not in lista.data
    assert b'data-rbac-action="crear"' in lista.data
    assert re.search(
        rb'<button[^>]*data-rbac-action="crear"[^>]*disabled', lista.data
    )
    assert re.search(
        rb'<button[^>]*data-rbac-action="editar"[^>]*disabled', lista.data
    )
    assert re.search(
        rb'<button[^>]*data-rbac-action="eliminar"[^>]*disabled', lista.data
    )
    assert re.search(
        rb'<button[^>]*id="btnGuardarEdicion"[^>]*disabled', lista.data
    )
    assert b'window.INVISAP_RBAC' in lista.data
    assert formulario.status_code == 403
    assert b'Acceso denegado' in formulario.data
    assert url_edicion.status_code == 403
    assert b'No tienes permiso' in url_edicion.data


def test_crear_requiere_permiso_crear_y_actualizar_requiere_editar(
    client, monkeypatch
):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Lectura')
    llamadas = []
    monkeypatch.setattr(
        router_home,
        'crear_solicitud',
        lambda datos, datos_sesion: llamadas.append(True)
        or {'success': True, 'id': 42, 'message': 'Creada'},
    )

    sin_permiso_crear = client.post('/api/solicitudes/crear', data={})
    sin_permiso_editar = client.post(
        '/api/solicitudes/1/actualizar-estatus', json={'estatus': 'En Proceso'}
    )
    assert sin_permiso_crear.status_code == 403
    assert sin_permiso_editar.status_code == 403
    assert llamadas == []

    with client.session_transaction() as datos:
        datos['rol'] = 'Operador Solicitudes'
    monkeypatch.setattr(
        'routers.router_home.BitacoraService.registrar_accion',
        lambda *args, **kwargs: None,
    )
    con_permiso_crear = client.post('/api/solicitudes/crear', data={})
    assert con_permiso_crear.status_code == 200
    assert llamadas == [True]


def test_permisos_de_ver_no_autorizan_eliminar(client, monkeypatch):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Lectura')

    respuesta = client.get('/evidencias/eliminar/77')

    assert respuesta.status_code == 403


def test_manual_se_protege_tambien_al_abrir_el_pdf_directamente(
    client, monkeypatch
):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Solo Lectura')

    assert client.get('/manual-sistema').status_code == 403
    assert client.get(
        '/static/manuals/Manual_del_Sistema_INVILARA.pdf'
    ).status_code == 403

    with client.session_transaction() as datos:
        datos['rol'] = 'Solo Manual'
    pagina = client.get('/manual-sistema')
    assert pagina.status_code == 200
    assert b'/api/manual-sistema/pdf' in pagina.data
    assert client.get('/api/manual-sistema/pdf').status_code == 200
    assert client.get(
        '/static/manuals/Manual_del_Sistema_INVILARA.pdf'
    ).status_code == 200


def test_inicio_redirige_al_primer_modulo_autorizado(client, monkeypatch):
    _activar_permisos_de_prueba(monkeypatch)
    _iniciar_sesion(client, 'Operador Solicitudes')

    respuesta = client.get('/')

    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith('/lista-de-solicitudes')


def test_asignar_rol_no_puede_elevar_permisos_del_creador(monkeypatch):
    roles = [
        {'nombre': 'Operador Solicitudes'},
        {'nombre': 'Recepcionista'},
        {'nombre': 'Administrador'},
    ]
    modulos = [
        {'nombre': 'solicitudes'},
        {'nombre': 'usuarios'},
        {'nombre': 'reportes'},
    ]
    permisos_por_rol = {
        ('Operador Solicitudes', 'solicitudes'): {
            'puede_ver': 1, 'puede_crear': 1,
        },
        ('Operador Solicitudes', 'usuarios'): {'puede_crear': 1},
        ('Recepcionista', 'solicitudes'): {
            'puede_ver': 1, 'puede_crear': 1,
        },
        ('Administrador', 'solicitudes'): {
            'puede_ver': 1, 'puede_crear': 1,
            'puede_editar': 1, 'puede_eliminar': 1,
        },
        ('Administrador', 'usuarios'): {
            'puede_ver': 1, 'puede_crear': 1,
            'puede_editar': 1, 'puede_eliminar': 1,
        },
        ('Administrador', 'reportes'): {'puede_ver': 1},
    }

    monkeypatch.setattr(RolModel, 'consultar_activos', lambda self: roles)
    monkeypatch.setattr(ModuloModel, 'consultar_activos', lambda self: modulos)
    monkeypatch.setattr(
        RolPermisoModel,
        'obtener_permiso',
        lambda self, rol, user_id, modulo: permisos_por_rol.get(
            (rol, modulo), {}
        ),
    )

    with flask_app.test_request_context('/users/register'):
        session['rol'] = 'Operador Solicitudes'
        session['id'] = 92001
        assert UserController._validar_rol_asignable('Recepcionista') == (
            'Recepcionista', None, None
        )
        rol, error, codigo = UserController._validar_rol_asignable('Administrador')
        assert rol is None
        assert error == 'No puedes asignar un rol con más permisos que los tuyos.'
        assert codigo == 403
