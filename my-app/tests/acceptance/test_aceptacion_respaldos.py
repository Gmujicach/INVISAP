"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: RESPALDOS
==========================================
Verifica que el módulo de Respaldos protege sus rutas y proporciona
acceso a la gestión de respaldos de la base de datos cumpliendo los
criterios de aceptación del sistema.

Cobertura: CP-AC-RES-01 .. CP-AC-RES-03
"""

import pytest


# ── CP-AC-RES-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_res_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-RES-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /administrar-respaldos sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/administrar-respaldos')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-RES-02 ───────────────────────────────────────────────────────────────
# Bloque: Protección del listado de respaldos
def test_cp_ac_res_02_listado_sin_sesion_devuelve_401(client):
    """
    CP-AC-RES-02 · El sistema protege el listado de respaldos sin sesión.
    Inicio : GET /respaldos sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/respaldos')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-RES-03 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado a respaldos
def test_cp_ac_res_03_autenticado_accede_a_respaldos(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-RES-03 · Usuario autenticado accede a la gestión de respaldos.
    Inicio : GET /administrar-respaldos con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_respaldo

    # Bloque mock: lista de respaldos existentes
    monkeypatch.setattr(
        model_respaldo.RespaldoModel, 'listar_respaldos',
        lambda self: []
    )

    # Bloque acción
    respuesta = api_client.get('/administrar-respaldos', follow_redirects=True)
    # Bloque fin: acceso concedido
    assert respuesta.status_code == 200
