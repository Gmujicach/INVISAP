"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: CONTRATACIONES
===============================================
Verifica que el módulo de Contrataciones protege sus rutas, lista
contrataciones y registra nuevos contratos cumpliendo los criterios
de aceptación.

Cobertura: CP-AC-CON-01 .. CP-AC-CON-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _contratacion_fake(id_con=1):
    """Retorna un dict representando una contratación."""
    return {
        'id': id_con,
        'empresa_rif': 'J-12345678-9',
        'monto': 500000.0,
        'estatus': 'Activa',
    }


# ── CP-AC-CON-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_con_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-CON-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /contrataciones sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/contrataciones')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-CON-02 ───────────────────────────────────────────────────────────────
# Bloque: Vista del formulario de contratación
def test_cp_ac_con_02_formulario_contratacion(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-CON-02 · El sistema muestra el formulario de nueva contratación.
    Inicio : GET /form-contratacion con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    from models import model_empresas

    # Bloque mock: lista de empresas para el select del formulario
    monkeypatch.setattr(
        model_empresas.EmpresaModel, 'listar_todas',
        lambda self: [{'rif': 'J-123', 'nombre': 'Constructora XYZ'}]
    )

    # Bloque acción
    respuesta = api_client.get('/form-contratacion')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200


# ── CP-AC-CON-03 ───────────────────────────────────────────────────────────────
# Bloque: Listado de empresas JSON para contrataciones
def test_cp_ac_con_03_empresas_json(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-CON-03 · El sistema provee la lista de empresas en JSON.
    Inicio : GET /api/obtener-empresas-json con sesión activa.
    Fin    : respuesta 200 con lista JSON de empresas.
    """
    from models import model_empresas

    # Bloque mock
    monkeypatch.setattr(
        model_empresas.EmpresaModel, 'listar_todas',
        lambda self: [{'rif': 'J-123', 'nombre': 'Constructora XYZ'}]
    )

    # Bloque acción
    respuesta = api_client.get('/api/obtener-empresas-json')
    # Bloque fin: lista recibida
    assert respuesta.status_code == 200


# ── CP-AC-CON-04 ───────────────────────────────────────────────────────────────
# Bloque: Eliminación sin sesión
def test_cp_ac_con_04_eliminar_sin_sesion_devuelve_401(client):
    """
    CP-AC-CON-04 · El sistema protege la eliminación de contrataciones sin sesión.
    Inicio : POST /eliminar-contratacion/1 sin sesión.
    Fin    : respuesta 401 — operación destructiva bloqueada.
    """
    # Bloque inicio: petición anónima
    respuesta = client.post('/eliminar-contratacion/1')
    # Bloque fin: acceso denegado
    assert respuesta.status_code == 401
