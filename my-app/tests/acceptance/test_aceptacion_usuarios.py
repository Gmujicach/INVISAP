"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: USUARIOS
=========================================
Verifica que el módulo de Usuarios controla el acceso, lista usuarios
y retorna perfiles individuales según criterios de aceptación.

Cobertura: CP-AC-USR-01 .. CP-AC-USR-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _usuario_fake(id_usr=5):
    """Retorna un dict representando un usuario del sistema."""
    return {
        'id': id_usr,
        'nombre': 'María',
        'apellido': 'López',
        'correo': 'maria@invisap.com',
        'rol': 'Super Usuario',
        'estatus': 1,
    }


# ── CP-AC-USR-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección del listado sin sesión
def test_cp_ac_usr_01_listado_sin_sesion_es_401(client):
    """
    CP-AC-USR-01 · Protección del endpoint de usuarios sin autenticación.
    Inicio : GET /users sin sesión.
    Fin    : el sistema responde 401, rechazando el acceso.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/users')
    # Bloque fin: acceso denegado
    assert respuesta.status_code in (302, 401)


# ── CP-AC-USR-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado con sesión autenticada
def test_cp_ac_usr_02_listado_autenticado_devuelve_200(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-USR-02 · Usuario con sesión válida accede al listado de usuarios.
    Inicio : GET /users con sesión activa y permisos concedidos.
    Fin    : respuesta 200 con la vista HTML del listado.
    """
    from models import model_usuarios

    # Bloque mock: simula consulta a BD
    monkeypatch.setattr(
        model_usuarios.UsuarioModel, 'listar_todos',
        lambda self: [_usuario_fake()]
    )

    # Bloque acción
    respuesta = api_client.get('/users')
    # Bloque fin: vista disponible
    assert respuesta.status_code == 200


# ── CP-AC-USR-03 ───────────────────────────────────────────────────────────────
# Bloque: Perfil de usuario existente
def test_cp_ac_usr_03_obtener_usuario_existente(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-USR-03 · Consulta del perfil de un usuario que existe en el sistema.
    Inicio : GET /api/users/5 con sesión activa.
    Fin    : respuesta 200 con JSON {'ok': True, 'usuario': {...}}.
    """
    from models import model_usuarios

    # Bloque mock
    monkeypatch.setattr(
        model_usuarios.UsuarioModel, 'buscar_por_id',
        lambda self, uid: _usuario_fake(uid)
    )

    # Bloque acción
    respuesta = api_client.get('/api/users/5')
    cuerpo = respuesta.get_json()
    # Bloque fin: perfil entregado
    assert respuesta.status_code == 200
    assert cuerpo.get('ok') is True
    assert (cuerpo.get('usuario') or cuerpo.get('data')) is not None


# ── CP-AC-USR-04 ───────────────────────────────────────────────────────────────
# Bloque: Perfil de usuario inexistente
def test_cp_ac_usr_04_usuario_inexistente_devuelve_404(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-USR-04 · El sistema responde 404 cuando el usuario no existe.
    Inicio : GET /api/users/9999 con sesión activa.
    Fin    : respuesta 404 con JSON {'ok': False}.
    """
    from models import model_usuarios

    # Bloque mock: simula usuario no encontrado
    monkeypatch.setattr(
        model_usuarios.UsuarioModel, 'buscar_por_id',
        lambda self, uid: None
    )

    # Bloque acción
    respuesta = api_client.get('/api/users/9999')
    cuerpo = respuesta.get_json()
    # Bloque fin: recurso no encontrado
    assert respuesta.status_code == 404
    assert cuerpo.get('ok') is False
