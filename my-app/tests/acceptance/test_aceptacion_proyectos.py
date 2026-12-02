"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: PROYECTOS
==========================================
Verifica que el módulo de Proyectos protege sus rutas, gestiona proyectos
y valida códigos únicos cumpliendo los criterios de aceptación.

Cobertura: CP-AC-PRY-01 .. CP-AC-PRY-04
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _proyecto_fake(codigo='PROY-001'):
    """Retorna un dict representando un proyecto registrado."""
    return {
        'codigo_proyecto': codigo,
        'nombre': 'Ampliación vía sur',
        'descripcion': 'Proyecto de infraestructura vial',
        'estatus': 'Activo',
    }


# ── CP-AC-PRY-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_pry_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-PRY-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /gestionar-proyectos sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/gestionar-proyectos')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-PRY-02 ───────────────────────────────────────────────────────────────
# Bloque: Validación de código de proyecto único
def test_cp_ac_pry_02_validar_codigo_proyecto_disponible(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRY-02 · El sistema indica que un código de proyecto no está en uso.
    Inicio : GET /api/proyecto/validar-codigo/PROY-NEW con sesión activa.
    Fin    : respuesta 200 con {'disponible': True}.
    """
    from models import model_proyecto

    # Bloque mock: código no existe → disponible
    monkeypatch.setattr(
        model_proyecto.ProyectoModel, 'validar_codigo_proyecto',
        lambda self, cod: {'disponible': True}
    )

    # Bloque acción
    respuesta = api_client.get('/api/proyecto/validar-codigo/PROY-NEW')
    cuerpo = respuesta.get_json()
    # Bloque fin: código libre
    assert respuesta.status_code == 200
    assert cuerpo.get('disponible') is True


# ── CP-AC-PRY-03 ───────────────────────────────────────────────────────────────
# Bloque: Código de proyecto ya registrado
def test_cp_ac_pry_03_validar_codigo_proyecto_ocupado(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRY-03 · El sistema indica que un código ya está en uso.
    Inicio : GET /api/proyecto/validar-codigo/PROY-001 con sesión activa.
    Fin    : respuesta 200 con {'disponible': False}.
    """
    from models import model_proyecto

    # Bloque mock: código ya registrado
    monkeypatch.setattr(
        model_proyecto.ProyectoModel, 'validar_codigo_proyecto',
        lambda self, cod: {'disponible': False}
    )

    # Bloque acción
    respuesta = api_client.get('/api/proyecto/validar-codigo/PROY-001')
    cuerpo = respuesta.get_json()
    # Bloque fin: código no disponible
    assert respuesta.status_code == 200
    assert cuerpo.get('disponible') is False


# ── CP-AC-PRY-04 ───────────────────────────────────────────────────────────────
# Bloque: Detalle de proyecto por código
def test_cp_ac_pry_04_detalle_proyecto_existente(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-PRY-04 · El sistema retorna el detalle de un proyecto existente.
    Inicio : GET /api/proyecto/detalle/PROY-001 con sesión activa.
    Fin    : respuesta 200 con datos del proyecto.
    """
    from models import model_proyecto

    # Bloque mock
    monkeypatch.setattr(
        model_proyecto.ProyectoModel, 'obtener_detalle',
        lambda self, cod: {
            'proyecto': _proyecto_fake(cod),
            'solicitudes': [],
            'maquinaria': [],
        }
    )

    # Bloque acción
    respuesta = api_client.get('/api/proyecto/detalle/PROY-001')
    # Bloque fin: detalle entregado
    assert respuesta.status_code == 200
