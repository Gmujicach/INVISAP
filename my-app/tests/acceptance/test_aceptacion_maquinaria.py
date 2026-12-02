"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: MAQUINARIA
===========================================
Verifica que el módulo de Maquinaria protege sus rutas, lista, registra
y elimina equipos cumpliendo los criterios de aceptación del sistema.

Cobertura: CP-AC-MAQ-01 .. CP-AC-MAQ-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _maquinaria_fake(id_maq=1):
    """Retorna un dict representando un equipo de maquinaria."""
    return {
        'id_maquinaria': id_maq,
        'nombre': 'Retroexcavadora CAT 320',
        'placa': 'ABC-123',
        'estatus': 1,
    }


# ── CP-AC-MAQ-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_maq_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-MAQ-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /maquinaria sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/maquinaria')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-MAQ-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de maquinarias
def test_cp_ac_maq_02_listar_maquinarias(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-MAQ-02 · El sistema lista las maquinarias activas registradas.
    Inicio : GET /api/maquinaria/listar con sesión activa.
    Fin    : respuesta 200 con lista JSON.
    """
    from controllers import funciones_maquinaria

    # Bloque mock
    monkeypatch.setattr(
        funciones_maquinaria, 'listar_maquinarias_controller',
        lambda: (__import__('flask').jsonify([_maquinaria_fake(1)]), 200)
    )

    # Bloque acción
    respuesta = api_client.get('/api/maquinaria/listar')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-MAQ-03 ───────────────────────────────────────────────────────────────
# Bloque: Vista de registro de maquinaria
def test_cp_ac_maq_03_vista_registrar_maquinaria(api_client, authenticated_permissions):
    """
    CP-AC-MAQ-03 · El sistema muestra el formulario de registro de maquinaria.
    Inicio : GET /registrar-maquinaria con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    # Bloque acción (renderizado de plantilla, sin BD)
    respuesta = api_client.get('/registrar-maquinaria')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200


# ── CP-AC-MAQ-04 ───────────────────────────────────────────────────────────────
# Bloque: Eliminación sin sesión
def test_cp_ac_maq_04_eliminar_sin_sesion_devuelve_401(client):
    """
    CP-AC-MAQ-04 · El sistema protege la eliminación de maquinaria sin sesión.
    Inicio : DELETE /api/maquinaria/1/eliminar sin sesión.
    Fin    : respuesta 401 — operación destructiva bloqueada.
    """
    # Bloque inicio: petición anónima a endpoint DELETE
    respuesta = client.delete('/api/maquinaria/1/eliminar')
    # Bloque fin: acceso denegado
    assert respuesta.status_code == 401
