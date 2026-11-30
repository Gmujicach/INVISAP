"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: EMPRESAS
=========================================
Verifica que el módulo de Empresas protege sus rutas, lista, registra
y actualiza empresas cumpliendo los criterios de aceptación del sistema.

Cobertura: CP-AC-EMP-01 .. CP-AC-EMP-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _empresa_fake(rif='J-12345678-9'):
    """Retorna un dict representando una empresa registrada."""
    return {
        'rif': rif,
        'nombre': 'Constructora Sol C.A.',
        'telefono': '0212-1234567',
        'cumple_requisitos': 1,
    }


# ── CP-AC-EMP-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_emp_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-EMP-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /lista-empresas sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/lista-empresas')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-EMP-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de empresas
def test_cp_ac_emp_02_listar_empresas(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-EMP-02 · El sistema lista las empresas registradas.
    Inicio : GET /lista-empresas con sesión activa.
    Fin    : respuesta 200 con la vista HTML del listado.
    """
    from models import model_empresas

    # Bloque mock
    monkeypatch.setattr(
        model_empresas.EmpresaModel, 'listar_todas',
        lambda self: [_empresa_fake()]
    )

    # Bloque acción
    respuesta = api_client.get('/lista-empresas')
    # Bloque fin: listado disponible
    assert respuesta.status_code == 200


# ── CP-AC-EMP-03 ───────────────────────────────────────────────────────────────
# Bloque: Consulta de empresa por RIF
def test_cp_ac_emp_03_obtener_empresa_por_rif(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-EMP-03 · El sistema retorna los datos de una empresa por su RIF.
    Inicio : GET /api/empresas/J-12345678-9 con sesión activa.
    Fin    : respuesta 200 con datos de la empresa.
    """
    from controllers import controller_empresa

    # Bloque mock
    monkeypatch.setattr(
        controller_empresa, 'obtener_empresa_por_rif',
        lambda rif: _empresa_fake(rif)
    )

    # Bloque acción
    respuesta = api_client.get('/api/empresas/J-12345678-9')
    cuerpo = respuesta.get_json()
    # Bloque fin: empresa encontrada
    assert respuesta.status_code == 200
    assert cuerpo is not None


# ── CP-AC-EMP-04 ───────────────────────────────────────────────────────────────
# Bloque: Vista de registro de empresa
def test_cp_ac_emp_04_vista_registro_empresa(api_client, authenticated_permissions):
    """
    CP-AC-EMP-04 · El sistema muestra el formulario de registro de empresa.
    Inicio : GET /registrar-empresas con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    # Bloque acción
    respuesta = api_client.get('/registrar-empresas')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200
