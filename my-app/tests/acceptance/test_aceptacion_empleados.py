"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: EMPLEADOS
==========================================
Verifica que el módulo de Empleados protege sus rutas, lista y busca
empleados cumpliendo los criterios de aceptación del sistema.

Cobertura: CP-AC-EML-01 .. CP-AC-EML-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _empleado_fake(id_emp=1):
    """Retorna un dict representando un empleado registrado."""
    return {
        'id': id_emp,
        'nombre': 'Pedro',
        'apellido': 'González',
        'cedula': '15987456',
        'cargo': 'Ingeniero Civil',
        'estatus': 1,
    }


# ── CP-AC-EML-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_eml_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-EML-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /empleados sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/empleados')
    # Bloque fin: rechazo
    assert respuesta.status_code == 401


# ── CP-AC-EML-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de empleados
def test_cp_ac_eml_02_listar_empleados(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-EML-02 · El sistema lista los empleados registrados.
    Inicio : GET /empleados con sesión activa.
    Fin    : respuesta 200 con la vista HTML del listado.
    """
    from models import model_empleados

    # Bloque mock
    monkeypatch.setattr(
        model_empleados.EmpleadoModel, 'listar_todos',
        lambda self: [_empleado_fake()]
    )

    # Bloque acción
    respuesta = api_client.get('/empleados')
    # Bloque fin: listado disponible
    assert respuesta.status_code == 200


# ── CP-AC-EML-03 ───────────────────────────────────────────────────────────────
# Bloque: Vista de registro de empleado
def test_cp_ac_eml_03_vista_registrar_empleado(api_client, authenticated_permissions):
    """
    CP-AC-EML-03 · El sistema muestra el formulario de registro de empleado.
    Inicio : GET /registrar-empleado con sesión activa.
    Fin    : respuesta 200 con la vista HTML.
    """
    # Bloque acción
    respuesta = api_client.get('/registrar-empleado')
    # Bloque fin: formulario disponible
    assert respuesta.status_code == 200


# ── CP-AC-EML-04 ───────────────────────────────────────────────────────────────
# Bloque: Vista de edición de empleado
def test_cp_ac_eml_04_vista_editar_empleado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-EML-04 · El sistema muestra la vista de edición de un empleado.
    Inicio : GET /editar-empleado/1 con sesión activa.
    Fin    : respuesta 200 con la vista de edición.
    """
    from models import model_empleados

    # Bloque mock
    monkeypatch.setattr(
        model_empleados.EmpleadoModel, 'buscar_por_id',
        lambda self, id_emp: _empleado_fake(id_emp)
    )

    # Bloque acción
    respuesta = api_client.get('/editar-empleado/1')
    # Bloque fin: vista disponible
    assert respuesta.status_code == 200
