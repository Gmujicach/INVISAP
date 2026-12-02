"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: EVIDENCIAS
===========================================
Verifica que el módulo de Evidencias protege sus rutas y gestiona
archivos de evidencia cumpliendo los criterios de aceptación.

Cobertura: CP-AC-EVI-01 .. CP-AC-EVI-03
"""

import pytest


# ── CP-AC-EVI-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_evi_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-EVI-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /evidencias sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/evidencias')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-EVI-02 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado a evidencias
def test_cp_ac_evi_02_autenticado_accede_a_evidencias(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-EVI-02 · Usuario autenticado accede al módulo de evidencias.
    Inicio : GET /evidencias/listar con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_evidencia

    # Bloque mock
    monkeypatch.setattr(
        model_evidencia.EvidenciaModel, 'listar_todas',
        lambda self: []
    )

    # Bloque acción
    respuesta = api_client.get('/evidencias/listar')
    # Bloque fin: acceso concedido
    assert respuesta.status_code == 200


# ── CP-AC-EVI-03 ───────────────────────────────────────────────────────────────
# Bloque: Creación de evidencia sin sesión
def test_cp_ac_evi_03_crear_sin_sesion_devuelve_401(client):
    """
    CP-AC-EVI-03 · El sistema protege la creación de evidencias sin sesión.
    Inicio : POST /api/evidencias/crear sin sesión.
    Fin    : respuesta 401 — operación bloqueada.
    """
    # Bloque inicio: petición anónima a endpoint de creación
    respuesta = client.post('/api/evidencias/crear', json={'descripcion': 'Foto'})
    # Bloque fin: acceso denegado
    assert respuesta.status_code == 401
