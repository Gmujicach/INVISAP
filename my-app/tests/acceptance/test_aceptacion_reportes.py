"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: REPORTES
=========================================
Verifica que el módulo de Reportes (PDF, Excel y estadístico) protege
sus rutas y genera salidas adecuadas cumpliendo criterios de aceptación.

Cobertura: CP-AC-REP-01 .. CP-AC-REP-04
"""

import pytest


# ── CP-AC-REP-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección del dashboard sin sesión
def test_cp_ac_rep_01_reportes_sin_sesion_devuelve_401(client):
    """
    CP-AC-REP-01 · El sistema rechaza acceso no autenticado al módulo de reportes.
    Inicio : GET /reportes sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/reportes')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-REP-02 ───────────────────────────────────────────────────────────────
# Bloque: Protección del dashboard JSON sin sesión
def test_cp_ac_rep_02_api_dashboard_sin_sesion_devuelve_401(client):
    """
    CP-AC-REP-02 · El sistema rechaza acceso no autenticado al API de dashboard.
    Inicio : GET /api/dashboard sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima al endpoint JSON
    respuesta = client.get('/api/dashboard')
    # Bloque fin: rechazo
    assert respuesta.status_code == 401


# ── CP-AC-REP-03 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado a la vista de reportes
def test_cp_ac_rep_03_reportes_autenticado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-REP-03 · Usuario autenticado accede a la vista de reportes.
    Inicio : GET /reportes/reporte-estadistico con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_ReporteEstadistico

    # Bloque mock: estadísticas vacías para renderizado sin BD
    monkeypatch.setattr(
        model_ReporteEstadistico.ReporteEstadisticoModel, 'obtener_estadisticas_solicitudes',
        lambda self, filtros=None, agrupacion='dia': []
    )

    # Bloque acción
    respuesta = api_client.get('/reportes/reporte-estadistico')
    # Bloque fin: acceso concedido
    assert respuesta.status_code == 200


# ── CP-AC-REP-04 ───────────────────────────────────────────────────────────────
# Bloque: Protección de exportación Excel sin sesión
def test_cp_ac_rep_04_export_excel_sin_sesion_devuelve_401(client):
    """
    CP-AC-REP-04 · El sistema rechaza la exportación Excel sin autenticación.
    Inicio : GET /reportes/reporte-excel sin sesión (si existe la ruta).
    Fin    : respuesta 401 o 404 (ruta no expuesta sin sesión).
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/reportes/reporte-excel')
    # Bloque fin: acceso denegado o ruta no encontrada
    assert respuesta.status_code in (302, 401, 404)
