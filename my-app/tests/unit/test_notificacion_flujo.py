"""Pruebas del flujo de notificaciones entre módulos.

Cadena verificada: Solicitud → Proyecto → Contratación → Obra → Inspección
→ Publicación (y Informe de Avance → Publicación). Al crearse un registro se
notifica a quienes tienen permiso en el módulo siguiente, con un mensaje
informativo que incluye los datos clave del registro de origen, y nunca al
propio autor de la acción.
"""
from unittest.mock import Mock, patch

from models.model_notificacion import NotificacionModel
from services.bitacora_service import BitacoraService
from services import notificacion_flujo_service as flujo

SESION_AUTOR = {'id': 99, 'name_surname': 'Autor Prueba'}


def _ejecutar(fn, ids_modulo=(10, 99, 11, 10)):
    """Corre `fn` con destinatarios simulados y devuelve las llamadas a crear.

    ids_modulo incluye al autor (99) y un duplicado (10) a propósito: el
    servicio debe excluir al autor y no repetir destinatarios.
    """
    with patch.object(NotificacionModel, 'ids_por_modulo', return_value=list(ids_modulo)) as por_modulo, \
            patch.object(NotificacionModel, 'crear', return_value=True) as crear:
        total = fn()
        llamadas = [call.args for call in crear.call_args_list]
        return total, llamadas, por_modulo


def test_solicitud_creada_avisa_a_proyectos():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_solicitud_creada(
        12,
        {
            'tipo_solicitud': 'Comunidad',
            'com_parroquia': 'Catedral',
            'com_municipio': 'Iribarren',
            'problematica': 'Falta de alumbrado público en la calle principal',
        },
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('proyectos')
    assert total == 2
    assert [l[0] for l in llamadas] == [10, 11]
    uid, modulo, titulo, mensaje, enlace, creado_por, creado_por_id = llamadas[0]
    assert modulo == 'Proyectos'
    assert titulo == 'Nueva solicitud registrada'
    assert enlace == '/gestionar-proyectos'
    assert 'solicitud #12' in mensaje
    assert 'Comunidad' in mensaje and 'Catedral' in mensaje
    assert 'alumbrado público' in mensaje
    assert 'Proyectos' in mensaje
    assert creado_por == 'Autor Prueba' and creado_por_id == 99


def test_proyecto_creado_avisa_a_contrataciones():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_proyecto_creado(
        {
            'Codigo_p': 'PROY-001',
            'solicitud_id_p': '12',
            'estimacion_costo': '15000',
            'nombre_proyectista': 'Elena Riera',
        },
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('contrataciones')
    assert total == 2
    _, modulo, titulo, mensaje, enlace, _, _ = llamadas[0]
    assert modulo == 'Contrataciones'
    assert 'PROY-001' in mensaje and 'solicitud #12' in mensaje
    assert 'Elena Riera' in mensaje
    assert enlace == '/contrataciones'


def test_contratacion_creada_avisa_a_obras():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_contratacion_creada(
        {
            'numero_contrato': 'CT-2026-07',
            'empresa_ganadora': 'Constructora Andina',
            'monto': '25000.00',
            'descripcion': 'Reparación de la vialidad principal',
        },
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('obras')
    assert total == 2
    _, modulo, titulo, mensaje, enlace, _, _ = llamadas[0]
    assert modulo == 'Obras'
    assert 'CT-2026-07' in mensaje and 'Constructora Andina' in mensaje
    assert '25000.00' in mensaje
    assert enlace == '/gestionar-obras'


def test_obra_creada_avisa_a_inspecciones():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_obra_creada(
        {
            'titulo_obra': 'Cancha techada La Mora',
            'ubicacion_obra': 'Cabudare',
            'gestionar_proyectos_codigo_proyecto': 'PROY-001',
            'porcentaje_avance_obra': '0',
        },
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('inspecciones')
    assert total == 2
    _, modulo, titulo, mensaje, enlace, _, _ = llamadas[0]
    assert modulo == 'Inspecciones'
    assert 'Cancha techada La Mora' in mensaje
    assert 'PROY-001' in mensaje
    assert enlace == '/inspecciones'


def test_inspeccion_creada_avisa_a_publicaciones():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_inspeccion_creada(
        8,
        {
            'tipo_inspeccion': 'Inicial',
            'fecha_inspeccion': '2026-12-14',
            'obra_id_obra': '4',
            'observaciones': 'Terreno apto para la ejecución',
        },
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('publicaciones')
    assert total == 2
    _, modulo, titulo, mensaje, enlace, _, _ = llamadas[0]
    assert modulo == 'Publicaciones'
    assert 'inspección #8' in mensaje and 'obra #4' in mensaje
    assert enlace == '/lista-publicaciones'


def test_informe_creado_avisa_a_publicaciones():
    total, llamadas, por_modulo = _ejecutar(lambda: flujo.notificar_informe_creado(
        5,
        {'tipo_informe': 'Mensual', 'porcentaje_avance': '45'},
        SESION_AUTOR,
    ))
    por_modulo.assert_called_once_with('publicaciones')
    assert total == 2
    _, modulo, titulo, mensaje, enlace, _, _ = llamadas[0]
    assert modulo == 'Publicaciones'
    assert 'informe de avance #5' in mensaje and '45%' in mensaje
    assert enlace == '/lista-publicaciones'


def test_respaldo_por_roles_cuando_no_hay_permisos_sembrados():
    with patch.object(NotificacionModel, 'ids_por_modulo', return_value=[]) as por_modulo, \
            patch.object(NotificacionModel, 'ids_por_rol',
                         side_effect=lambda rol: [20] if rol == 'Proyectista' else []) as por_rol, \
            patch.object(NotificacionModel, 'crear', return_value=True) as crear:
        total = flujo.notificar_solicitud_creada(3, {'tipo_solicitud': 'Particular'}, SESION_AUTOR)
    assert por_modulo.called
    assert por_rol.call_args_list[0].args == ('Proyectista',)
    assert total == 1
    assert crear.call_args.args[0] == 20


def test_ids_por_modulo_usa_permisos_efectivos():
    conexion = Mock()
    cursor = conexion.cursor.return_value
    cursor.fetchall.return_value = [{'id_usuarios': 7}, {'id_usuarios': 9}]
    with patch.object(NotificacionModel, 'obtener_conexion_seguridad', return_value=conexion):
        ids = NotificacionModel().ids_por_modulo('proyectos')
    assert ids == [7, 9]
    sql = cursor.execute.call_args.args[0]
    assert 'roles_permisos' in sql
    assert 'usuarios_permisos' in sql
    assert 'modulos' in sql
    assert cursor.execute.call_args.args[1] == ('proyectos',)


def test_bitacora_no_notifica_generico_en_modulos_del_flujo():
    sesion = {'id': 5, 'name_surname': 'Ana'}
    with patch('models.model_bitacora.BitacoraModel.registrar', return_value=True), \
            patch('models.model_notificacion.notificar_a_roles') as notificar:
        assert BitacoraService.registrar_accion(sesion, 'Proyectos', 'CREAR', 'Proyecto X') is True
        notificar.assert_not_called()

        assert BitacoraService.registrar_accion(sesion, 'Empleados', 'CREAR', 'Empleado X') is True
        notificar.assert_called_once()
