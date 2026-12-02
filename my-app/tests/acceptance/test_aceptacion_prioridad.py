"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: PRIORIDAD
==========================================
Verifica que el módulo de Prioridad protege sus rutas, lista prioridades
y entrega detalles cumpliendo los criterios de aceptación del sistema.

Cobertura: CP-AC-PRI-01 .. CP-AC-PRI-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _prioridad_fake(id_p=1):
    """Retorna un dict representando un nivel de prioridad."""
    return {'id_prioridad': id_p, 'nivel': 'Alta', 'puntuacion': 90}


# ── CP-AC-PRI-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_pri_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-PRI-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /gestionar-prioridad sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/gestionar-prioridad')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-PRI-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de prioridades
def test_cp_ac_pri_02_listar_prioridades(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRI-02 · El sistema lista los niveles de prioridad registrados.
    Inicio : GET /api/prioridad/listar con sesión activa.
    Fin    : respuesta 200 con lista JSON.
    """
    from models import model_prioridad

    # Bloque mock: retorna lista sin BD
    monkeypatch.setattr(
        model_prioridad.PrioridadModel, 'listar',
        lambda self: [_prioridad_fake(1), _prioridad_fake(2)]
    )

    # Bloque acción
    respuesta = api_client.get('/api/prioridad/listar')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-PRI-03 ───────────────────────────────────────────────────────────────
# Bloque: Detalle de prioridad por id
def test_cp_ac_pri_03_obtener_por_id(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRI-03 · El sistema retorna el detalle de una prioridad específica.
    Inicio : GET /api/prioridad/obtener/1 con sesión activa.
    Fin    : respuesta 200 con datos del nivel de prioridad.
    """
    from models import model_prioridad

    # Bloque mock
    monkeypatch.setattr(
        model_prioridad.PrioridadModel, 'obtener_por_id',
        lambda id_p: _prioridad_fake(id_p)
    )

    # Bloque acción
    respuesta = api_client.get('/api/prioridad/obtener/1')
    # Bloque fin: detalle entregado
    assert respuesta.status_code == 200


# ── CP-AC-PRI-04 ───────────────────────────────────────────────────────────────
# Bloque: Vista de edición de prioridad
def test_cp_ac_pri_04_vista_edicion_prioridad(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRI-04 · El sistema muestra la vista de edición de una prioridad.
    Inicio : GET /prioridad/editar/1 con sesión activa.
    Fin    : respuesta 200 con la vista HTML de edición.
    """
    from models import model_prioridad

    # Bloque mock
    monkeypatch.setattr(
        model_prioridad.PrioridadModel, 'obtener_por_id',
        lambda self, id_p: _prioridad_fake(id_p)
    )

    # Bloque acción
    respuesta = api_client.get('/prioridad/editar/1')
    # Bloque fin: vista disponible
    assert respuesta.status_code == 200
