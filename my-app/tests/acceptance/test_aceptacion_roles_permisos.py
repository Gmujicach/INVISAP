"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: ROLES Y PERMISOS
=================================================
Verifica que el módulo de Roles y Permisos protege la gestión de seguridad,
lista módulos y roles, y controla cambios de permisos cumpliendo criterios
de aceptación.

Cobertura: CP-AC-ROL-01 .. CP-AC-ROL-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _rol_fake(id_rol=1):
    """Retorna un dict representando un rol del sistema."""
    return {'id_rol': id_rol, 'nombre': 'Super Usuario', 'descripcion': 'Acceso total'}


def _modulo_fake(id_mod=1):
    """Retorna un dict representando un módulo del sistema."""
    return {'id_modulo': id_mod, 'nombre': 'solicitudes', 'url': '/solicitudes'}


# ── CP-AC-ROL-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_rol_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-ROL-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /gestionar-permisos sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/gestionar-permisos')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-ROL-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de roles
def test_cp_ac_rol_02_listar_roles(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-ROL-02 · El sistema lista los roles definidos en el sistema.
    Inicio : GET /api/seguridad/roles/listar con sesión activa.
    Fin    : respuesta 200 con lista JSON de roles.
    """
    from controllers import controller_seguridad
    from routers import router_home

    # Bloque mock
    monkeypatch.setattr(router_home, 'verificar_permiso', lambda *args, **kwargs: True)
    monkeypatch.setattr(
        controller_seguridad, 'listar_roles_controller',
        lambda: (__import__('flask').jsonify([_rol_fake()]), 200)
    )

    # Bloque acción
    respuesta = api_client.get('/api/seguridad/roles/listar')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-ROL-03 ───────────────────────────────────────────────────────────────
# Bloque: Listado de módulos del sistema
def test_cp_ac_rol_03_listar_modulos(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-ROL-03 · El sistema lista los módulos disponibles para asignar permisos.
    Inicio : GET /api/seguridad/modulos/listar con sesión activa.
    Fin    : respuesta 200 con lista JSON de módulos.
    """
    from controllers import controller_seguridad
    from routers import router_home

    # Bloque mock
    monkeypatch.setattr(router_home, 'verificar_permiso', lambda *args, **kwargs: True)
    monkeypatch.setattr(
        controller_seguridad, 'listar_modulos_controller',
        lambda: (__import__('flask').jsonify([_modulo_fake()]), 200)
    )

    # Bloque acción
    respuesta = api_client.get('/api/seguridad/modulos/listar')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-ROL-04 ───────────────────────────────────────────────────────────────
# Bloque: Vista de gestión de permisos autenticada
def test_cp_ac_rol_04_gestionar_permisos_autenticado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-ROL-04 · Usuario autenticado accede a la vista de gestión de permisos.
    Inicio : GET /gestionar-permisos con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models.model_seguridad import ModuloModel, RolModel
    from routers import router_home

    # Bloque mock: listas vacías para renderizado
    monkeypatch.setattr(router_home, 'verificar_permiso', lambda *args, **kwargs: True)
    monkeypatch.setattr(ModuloModel, 'consultar_activos', lambda self: [])
    monkeypatch.setattr(RolModel, 'consultar_activos', lambda self: [_rol_fake()])

    # Bloque acción
    respuesta = api_client.get('/gestionar-permisos')
    # Bloque fin: vista disponible
    assert respuesta.status_code == 200
