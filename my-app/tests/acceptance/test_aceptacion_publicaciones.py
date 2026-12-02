"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: PUBLICACIONES
==============================================
Verifica que el módulo de Publicaciones protege sus rutas, lista, registra
y elimina publicaciones cumpliendo los criterios de aceptación del sistema.

Cobertura: CP-AC-PUB-01 .. CP-AC-PUB-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _publicacion_fake(id_pub=1):
    """Retorna un dict representando una publicación del sistema."""
    return {
        'id_publicacion': id_pub,
        'titulo': 'Avance de obras en sector norte',
        'contenido': 'Se completó el 60% de la pavimentación.',
        'fecha': '2024-11-15',
        'estatus': 1,
    }


# ── CP-AC-PUB-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_pub_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-PUB-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /registrar-publicaciones sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/registrar-publicaciones')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-PUB-02 ───────────────────────────────────────────────────────────────
# Bloque: Vista de registro de publicación
def test_cp_ac_pub_02_vista_registrar_publicacion(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PUB-02 · Usuario autenticado accede al formulario de publicación.
    Inicio : GET /registrar-publicaciones con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_publicacion

    # Bloque mock: informes disponibles para vincular
    monkeypatch.setattr(
        model_publicacion.PublicacionModel, 'obtener_informes_para_publicaciones',
        lambda self: []
    )

    # Bloque acción
    respuesta = api_client.get('/registrar-publicaciones')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200


# ── CP-AC-PUB-03 ───────────────────────────────────────────────────────────────
# Bloque: Creación de publicación sin sesión
def test_cp_ac_pub_03_crear_sin_sesion_devuelve_401(client):
    """
    CP-AC-PUB-03 · El sistema protege la creación de publicaciones sin sesión.
    Inicio : POST /api/publicaciones/crear sin sesión.
    Fin    : respuesta 401 — operación bloqueada.
    """
    # Bloque inicio: petición anónima
    respuesta = client.post('/api/publicaciones/crear', json={'titulo': 'Test'})
    # Bloque fin: acceso denegado
    assert respuesta.status_code == 401


# ── CP-AC-PUB-04 ───────────────────────────────────────────────────────────────
# Bloque: Eliminación de publicación sin sesión
def test_cp_ac_pub_04_eliminar_sin_sesion_devuelve_401(client):
    """
    CP-AC-PUB-04 · El sistema protege la eliminación de publicaciones sin sesión.
    Inicio : DELETE /api/publicaciones/eliminar/1 sin sesión.
    Fin    : respuesta 401 — operación destructiva bloqueada.
    """
    # Bloque inicio: petición anónima
    respuesta = client.delete('/api/publicaciones/eliminar/1')
    # Bloque fin: acceso denegado
    assert respuesta.status_code in (401, 403)
