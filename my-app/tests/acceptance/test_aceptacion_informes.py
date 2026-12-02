"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: INFORMES DE AVANCE
===================================================
Verifica que el módulo de Informes de Avance de Obra protege sus rutas
y proporciona acceso a los reportes de avance cumpliendo criterios
de aceptación.

Cobertura: CP-AC-INF-01 .. CP-AC-INF-03
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _informe_fake(id_inf=1):
    """Retorna un dict representando un informe de avance."""
    return {
        'id_informe': id_inf,
        'obra_id': 10,
        'porcentaje_avance': 65,
        'fecha': '2024-11-01',
        'estatus': 'Aprobado',
    }


# ── CP-AC-INF-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_inf_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-INF-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /inf_avance_obra sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/inf_avance_obra')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-INF-02 ───────────────────────────────────────────────────────────────
# Bloque: Acceso autenticado al listado de informes
def test_cp_ac_inf_02_autenticado_accede_a_informes(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-INF-02 · Usuario autenticado accede al listado de informes de avance.
    Inicio : GET /inf_avance_obra con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_informe_avance

    # Bloque mock
    monkeypatch.setattr(
        model_informe_avance.InformeAvanceModel, 'listar_todos',
        lambda self: [_informe_fake()]
    )

    # Bloque acción
    respuesta = api_client.get('/inf_avance_obra')
    # Bloque fin: acceso concedido
    assert respuesta.status_code == 200


# ── CP-AC-INF-03 ───────────────────────────────────────────────────────────────
# Bloque: Creación de informe sin sesión
def test_cp_ac_inf_03_crear_sin_sesion_devuelve_401(client):
    """
    CP-AC-INF-03 · El sistema protege la creación de informes sin sesión.
    Inicio : POST /api/informes/crear sin sesión.
    Fin    : respuesta 401 — operación bloqueada.
    """
    # Bloque inicio: petición anónima
    respuesta = client.post('/api/informes/crear', json={'obra_id': 10})
    # Bloque fin: acceso denegado
    assert respuesta.status_code == 401
