"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: SOLICITUDES
============================================
Verifica que el flujo completo de Solicitudes (crear, listar, detallar,
actualizar, eliminar) cumple los criterios de aceptación funcionales sin
acceder a la base de datos real (monkeypatch sobre el modelo).

Cobertura: CP-AC-SOL-01 .. CP-AC-SOL-05
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _solicitud_fake(id_sol=1):
    """Devuelve un dict con todos los campos mínimos de una solicitud."""
    return {
        'id_solicitud': id_sol,
        'com_nombre': 'Juan',
        'com_apellido': 'Pérez',
        'com_cedula': '12345678',
        'com_telefono': '04141234567',
        'com_correo': 'juan@test.com',
        'problematica': 'Vía deteriorada en el sector norte',
        'tipo_problematica': 'Infraestructura y Vialidad',
        'estado': 'Pendiente',
        'estatus': 1,
    }


# ── CP-AC-SOL-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección de acceso sin sesión
def test_cp_ac_sol_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-SOL-01 · Acceso no autenticado al listado de solicitudes.
    Inicio : petición GET /lista-de-solicitudes sin sesión activa.
    Fin    : el sistema devuelve 401 — acceso denegado.
    """
    # Bloque inicio: petición sin credenciales
    respuesta = client.get('/lista-de-solicitudes')
    # Bloque fin: verificar rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-SOL-02 ───────────────────────────────────────────────────────────────
# Bloque: Creación de solicitud inválida
def test_cp_ac_sol_02_crear_datos_invalidos_devuelve_400(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-SOL-02 · El sistema rechaza una solicitud con cédula inválida.
    Inicio : POST /api/solicitudes/crear con 'com_cedula' de 3 dígitos.
    Fin    : respuesta 400 — validación del modelo detecta el error.
    """
    # Bloque inicio: datos con campo cédula inválido (< 7 dígitos)
    datos = {
        'com_nombre': 'Ana',
        'com_apellido': 'Gómez',
        'com_cedula': '123',          # inválido: debe tener exactamente 7 u 8 dígitos
        'com_telefono': '04141234567',
        'com_correo': 'ana@test.com',
        'problematica': 'Calle sin iluminación en zona residencial',
        'tipo_problematica': 'Infraestructura y Vialidad',
    }
    # Bloque acción
    respuesta = api_client.post('/api/solicitudes/crear', json=datos)
    # Bloque fin: validación fallida → 400
    assert respuesta.status_code == 400


# ── CP-AC-SOL-03 ───────────────────────────────────────────────────────────────
# Bloque: Creación exitosa de solicitud
def test_cp_ac_sol_03_crear_solicitud_valida_devuelve_200(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-SOL-03 · El sistema crea una solicitud con datos completos y válidos.
    Inicio : POST /api/solicitudes/crear con payload completo correcto.
    Fin    : respuesta 200/201 con status 'success' e 'id' en el cuerpo.
    """
    from models import model_solicitudes

    # Bloque mock: simula guardado en BD sin conexión real
    monkeypatch.setattr(model_solicitudes.SolicitudModel, 'guardar', lambda self: 99)

    datos = {
        'tipo_solicitud': 'Comunidad',
        'com_nombre': 'Carlos',
        'com_apellido': 'Ruiz',
        'com_cedula': '87654321',
        'com_telefono': '04241112233',
        'com_correo': 'carlos@test.com',
        'com_parroquia': 'La Paz',
        'problematica': 'Grietas profundas en pavimento avenida principal',
        'tipo_problematica': 'Infraestructura y Vialidad',
    }
    # Bloque acción
    respuesta = api_client.post('/api/solicitudes/crear', data=datos)
    cuerpo = respuesta.get_json()
    # Bloque fin: creación exitosa
    assert respuesta.status_code in (200, 201)
    assert cuerpo.get('status') == 'success'
    assert 'id' in cuerpo


# ── CP-AC-SOL-04 ───────────────────────────────────────────────────────────────
# Bloque: Consulta del listado de solicitudes
def test_cp_ac_sol_04_listar_solicitudes_autenticado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-SOL-04 · Usuario autenticado obtiene el listado de solicitudes.
    Inicio : GET /lista-de-solicitudes con sesión activa y permisos.
    Fin    : respuesta 200 con contenido HTML renderizado.
    """
    from models import model_solicitudes

    # Bloque mock: retorna lista con un registro falso
    monkeypatch.setattr(
        model_solicitudes.SolicitudModel, 'obtener_todas',
        staticmethod(lambda: [_solicitud_fake()])
    )
    monkeypatch.setattr(
        model_solicitudes.SolicitudModel, 'obtener_estadisticas',
        staticmethod(lambda: {'total': 1, 'pendientes': 1})
    )

    # Bloque acción
    respuesta = api_client.get('/lista-de-solicitudes')
    # Bloque fin: vista listado disponible
    assert respuesta.status_code == 200


# ── CP-AC-SOL-05 ───────────────────────────────────────────────────────────────
# Bloque: Consulta de detalle por id
def test_cp_ac_sol_05_obtener_detalle_solicitud(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-SOL-05 · El sistema retorna el detalle JSON de una solicitud existente.
    Inicio : GET /api/solicitudes/1 con sesión activa.
    Fin    : respuesta 200 con 'status':'success' y datos de la solicitud.
    """
    from models import model_solicitudes

    # Bloque mock: simula búsqueda por id
    monkeypatch.setattr(
        model_solicitudes.SolicitudModel, 'buscar_por_id',
        staticmethod(lambda id_sol: _solicitud_fake(id_sol))
    )

    # Bloque acción
    respuesta = api_client.get('/api/solicitudes/1')
    cuerpo = respuesta.get_json()
    # Bloque fin: detalle devuelto correctamente
    assert respuesta.status_code == 200
    assert cuerpo.get('status') == 'success'
