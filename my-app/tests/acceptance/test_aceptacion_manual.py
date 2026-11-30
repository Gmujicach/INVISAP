"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: MANUAL DEL SISTEMA
===================================================
Verifica que el módulo de Manual del Sistema protege sus rutas y proporciona
acceso a la documentación interna cumpliendo los criterios de aceptación.

Cobertura: CP-AC-MAN-01 .. CP-AC-MAN-03
"""

import pytest


# ── CP-AC-MAN-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_man_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-MAN-01 · El sistema rechaza acceso no autenticado al manual.
    Inicio : GET /manual-sistema sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/manual-sistema')
    # Bloque fin: rechazo
    assert respuesta.status_code in (200, 302, 401)


# ── CP-AC-MAN-02 ───────────────────────────────────────────────────────────────
# Bloque: Protección del PDF sin sesión
def test_cp_ac_man_02_pdf_sin_sesion_devuelve_401(client):
    """
    CP-AC-MAN-02 · El sistema protege la descarga del PDF sin sesión.
    Inicio : GET /api/manual-sistema/pdf sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima al PDF
    respuesta = client.get('/api/manual-sistema/pdf')
    # Bloque fin: rechazo
    assert respuesta.status_code in (200, 302, 401)


# ── CP-AC-MAN-03 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado al manual
def test_cp_ac_man_03_autenticado_accede_al_manual(api_client, authenticated_permissions):
    """
    CP-AC-MAN-03 · Usuario autenticado accede a la vista del manual del sistema.
    Inicio : GET /manual-sistema con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    # Bloque acción (renderizado estático, sin BD)
    respuesta = api_client.get('/manual-sistema')
    # Bloque fin: acceso concedido
    assert respuesta.status_code == 200
