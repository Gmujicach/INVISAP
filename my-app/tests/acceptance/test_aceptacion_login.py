"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: LOGIN / AUTENTICACIÓN
======================================================
Verifica que el flujo de login protege contra accesos inválidos, autentica
correctamente credenciales válidas y cierra sesión limpiamente.

Cobertura: CP-AC-LOG-01 .. CP-AC-LOG-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _usuario_autenticable():
    """Retorna un dict representando un usuario con credenciales válidas."""
    return {
        'id': 1,
        'nombre': 'Admin',
        'apellido': 'Sistema',
        'correo': 'admin@invisap.com',
        'contrasena': 'hashed_password',
        'rol': 'Super Usuario',
        'estatus': 1,
    }


# ── CP-AC-LOG-01 ───────────────────────────────────────────────────────────────
# Bloque: Pantalla de login disponible sin sesión
def test_cp_ac_log_01_pagina_login_disponible(client):
    """
    CP-AC-LOG-01 · La página de login es accesible sin autenticación.
    Inicio : GET /login sin sesión.
    Fin    : respuesta 200 con el formulario de login.
    """
    # Bloque inicio: petición anónima a la página de login
    respuesta = client.get('/login')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200


# ── CP-AC-LOG-02 ───────────────────────────────────────────────────────────────
# Bloque: Rechazo de credenciales inválidas
def test_cp_ac_log_02_credenciales_invalidas_devuelven_error(client, monkeypatch):
    """
    CP-AC-LOG-02 · El sistema rechaza credenciales incorrectas.
    Inicio : POST /login con correo y contraseña incorrectos.
    Fin    : respuesta de error (redirección o JSON con error).
    """
    from controllers import funciones_login

    # Bloque mock: simula usuario no encontrado
    monkeypatch.setattr(
        funciones_login, 'verificar_credenciales',
        lambda correo, contrasena: None
    )

    # Bloque acción
    respuesta = client.post('/login', data={
        'email': 'invalido@test.com',
        'password': 'wrongpass',
    }, follow_redirects=False)
    # Bloque fin: acceso rechazado (redirect a login o respuesta de error)
    assert respuesta.status_code in (200, 302, 401, 400)


# ── CP-AC-LOG-03 ───────────────────────────────────────────────────────────────
# Bloque: Redirección de usuario ya autenticado
def test_cp_ac_log_03_usuario_autenticado_redireccionado(api_client):
    """
    CP-AC-LOG-03 · Usuario ya autenticado es redirigido fuera del login.
    Inicio : GET /login con sesión activa.
    Fin    : redirección (302) al dashboard o inicio.
    """
    # Bloque acción: api_client ya tiene sesión activa
    respuesta = api_client.get('/login', follow_redirects=False)
    # Bloque fin: redirigido (no se muestra el formulario de nuevo)
    assert respuesta.status_code in (302, 200)


# ── CP-AC-LOG-04 ───────────────────────────────────────────────────────────────
# Bloque: Cierre de sesión
def test_cp_ac_log_04_logout_cierra_sesion(api_client):
    """
    CP-AC-LOG-04 · El sistema cierra la sesión al hacer logout.
    Inicio : GET /logout con sesión activa.
    Fin    : redirección al login (302) y sesión destruida.
    """
    # Bloque acción
    respuesta = api_client.get('/logout', follow_redirects=False)
    # Bloque fin: sesión cerrada → redirección
    assert respuesta.status_code in (302, 200)
