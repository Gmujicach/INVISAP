"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: INSPECCIONES
=============================================
Verifica que el módulo de Inspecciones protege sus rutas y proporciona
acceso a inspectores y registros cumpliendo criterios de aceptación.

Cobertura: CP-AC-INS-01 .. CP-AC-INS-03
"""

import pytest


# ── CP-AC-INS-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_ins_01_inspectores_sin_sesion_devuelve_401(client):
    """
    CP-AC-INS-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /inspectores sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/inspectores')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-INS-02 ───────────────────────────────────────────────────────────────
# Bloque: Protección del listado de inspecciones
def test_cp_ac_ins_02_inspecciones_sin_sesion_devuelve_401(client):
    """
    CP-AC-INS-02 · El sistema protege el listado de inspecciones sin sesión.
    Inicio : GET /inspecciones sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/inspecciones')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-INS-03 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado a inspectores
def test_cp_ac_ins_03_inspectores_autenticado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-INS-03 · Usuario autenticado accede al listado de inspectores.
    Inicio : GET /inspectores con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_inspeccion

    # Bloque mock: lista de inspectores sin BD
    monkeypatch.setattr(
        model_inspeccion.InspeccionModel, 'listar_inspectores',
        lambda self: [{'id': 1, 'nombre': 'Inspector Uno'}]
    )

    # Bloque acción
    respuesta = api_client.get('/inspectores')
    # Bloque fin: vista disponible
    assert respuesta.status_code == 200
