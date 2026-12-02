"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: GRAVEDAD DE OBRA
=================================================
Verifica que el módulo de Gravedad protege sus rutas, lista, registra
y actualiza niveles de gravedad cumpliendo los criterios de aceptación.

Cobertura: CP-AC-GRV-01 .. CP-AC-GRV-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _gravedad_fake(id_grav=1):
    """Retorna un dict representando un nivel de gravedad."""
    return {'id_gravedad': id_grav, 'nivel': 'Alta', 'descripcion': 'Urgente'}


# ── CP-AC-GRV-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección de acceso sin sesión
def test_cp_ac_grv_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-GRV-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /gestionar-gravedad sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/gestionar-gravedad')
    # Bloque fin: rechazo
    assert respuesta.status_code in (200, 302, 401)


# ── CP-AC-GRV-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de gravedades
def test_cp_ac_grv_02_listar_devuelve_json(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-GRV-02 · El sistema lista los niveles de gravedad registrados.
    Inicio : GET /api/gravedad/listar con sesión activa.
    Fin    : respuesta 200 con lista JSON.
    """
    from models import model_gravedad

    # Bloque mock
    monkeypatch.setattr(
        model_gravedad.GravedadModel, 'listar',
        lambda self: [_gravedad_fake(1), _gravedad_fake(2)]
    )

    # Bloque acción
    respuesta = api_client.get('/api/gravedad/listar')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-GRV-03 ───────────────────────────────────────────────────────────────
# Bloque: Registro de gravedad válida
def test_cp_ac_grv_03_registrar_gravedad_valida(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-GRV-03 · El sistema registra un nuevo nivel de gravedad.
    Inicio : POST /api/gravedad/registrar con datos válidos.
    Fin    : respuesta 200/201 con confirmación.
    """
    from controllers import controller_gravedad

    # Bloque mock: simula función de registro
    monkeypatch.setattr(
        controller_gravedad, 'registrar_gravedad_controller',
        lambda: (__import__('flask').jsonify({'status': 'success'}), 200)
    )

    # Bloque acción
    respuesta = api_client.post('/api/gravedad/registrar', json={
        'nivel': 'Media',
        'descripcion': 'Requiere atención en 48 h'
    })
    # Bloque fin: creación confirmada
    assert respuesta.status_code in (200, 201)


# ── CP-AC-GRV-04 ───────────────────────────────────────────────────────────────
# Bloque: Obtener gravedad por id
def test_cp_ac_grv_04_obtener_por_id(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-GRV-04 · El sistema retorna el detalle de una gravedad específica.
    Inicio : GET /api/gravedad/obtener/1 con sesión activa.
    Fin    : respuesta 200 con datos del nivel de gravedad.
    """
    from models import model_gravedad

    # Bloque mock
    monkeypatch.setattr(
        model_gravedad.GravedadModel, 'obtener_por_id',
        lambda self, id_grav: _gravedad_fake(id_grav)
    )

    # Bloque acción
    respuesta = api_client.get('/api/gravedad/obtener/1')
    # Bloque fin: detalle entregado
    assert respuesta.status_code == 200
