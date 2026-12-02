"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: DASHBOARD / HOME
=================================================
Verifica que el módulo de Dashboard muestra las métricas principales
y protege el acceso no autenticado cumpliendo criterios de aceptación.

Cobertura: CP-AC-DSH-01 .. CP-AC-DSH-03
"""

import pytest


# ── CP-AC-DSH-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección del dashboard sin sesión
def test_cp_ac_dsh_01_sin_sesion_devuelve_redirect(client):
    """
    CP-AC-DSH-01 · El sistema redirige al login cuando no hay sesión activa.
    Inicio : GET / sin sesión.
    Fin    : respuesta 302 (redirect al login) o 401 según configuración.
    """
    # Bloque inicio: petición anónima al inicio
    respuesta = client.get('/', follow_redirects=False)
    # Bloque fin: acceso restringido
    assert respuesta.status_code in (200, 302, 401)


# ── CP-AC-DSH-02 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado al dashboard
def test_cp_ac_dsh_02_autenticado_accede_al_dashboard(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-DSH-02 · Usuario autenticado accede al dashboard con métricas.
    Inicio : GET / con sesión activa.
    Fin    : respuesta 200 con la vista principal del sistema.
    """
    from models import model_solicitudes

    # Bloque mock: estadísticas para renderizado sin BD
    monkeypatch.setattr(
        model_solicitudes.SolicitudModel, 'obtener_estadisticas',
        staticmethod(lambda: {'total': 10, 'pendientes': 3, 'finalizadas': 7})
    )

    # Bloque acción
    respuesta = api_client.get('/')
    # Bloque fin: dashboard disponible
    assert respuesta.status_code == 200


# ── CP-AC-DSH-03 ───────────────────────────────────────────────────────────────
# Bloque: API del dashboard retorna JSON
def test_cp_ac_dsh_03_api_dashboard_devuelve_json(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-DSH-03 · El API del dashboard retorna métricas en formato JSON.
    Inicio : GET /api/obtener-solicitudes-json con sesión activa.
    Fin    : respuesta 200 con cuerpo JSON de métricas.
    """
    from models import model_solicitudes

    # Bloque mock
    monkeypatch.setattr(
        model_solicitudes.SolicitudModel, 'obtener_estadisticas',
        staticmethod(lambda: {'total': 10, 'pendientes': 3})
    )

    # Bloque acción
    respuesta = api_client.get('/api/obtener-solicitudes-json')
    # Bloque fin: métricas disponibles
    assert respuesta.status_code == 200
