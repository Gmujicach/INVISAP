"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: OBRAS
======================================
Verifica que el módulo de Obras protege sus rutas, lista estados,
entrega detalles y valida contrataciones según los criterios de aceptación.

Cobertura: CP-AC-OBR-01 .. CP-AC-OBR-05
"""

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _obra_fake(id_obra=10):
    """Retorna un dict representando una obra registrada."""
    return {
        'id': id_obra,
        'nombre': 'Repavimentación Av. Bolívar',
        'estado': 'En ejecución',
        'contratacion_id': 3,
    }


# ── CP-AC-OBR-01 ───────────────────────────────────────────────────────────────
# Bloque: Acceso sin sesión al listado de obras
def test_cp_ac_obr_01_gestionar_obras_sin_sesion_es_401(client):
    """
    CP-AC-OBR-01 · Protección de /gestionar-obras sin autenticación.
    Inicio : GET /gestionar-obras sin sesión.
    Fin    : respuesta 401 — acceso denegado.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/gestionar-obras')
    # Bloque fin: rechazo de acceso
    assert respuesta.status_code in (302, 401)


# ── CP-AC-OBR-02 ───────────────────────────────────────────────────────────────
# Bloque: Listado de estados disponibles
def test_cp_ac_obr_02_estados_obra_devuelve_lista(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-OBR-02 · El sistema retorna la lista de estados de obra en JSON.
    Inicio : GET /api/obra/estados con sesión activa.
    Fin    : respuesta 200 con lista no vacía de estados.
    """
    from models import model_obra

    # Bloque mock: lista de estados sin BD
    monkeypatch.setattr(
        model_obra.ObraModel, 'listar_estados',
        lambda self: [{'id': 1, 'nombre': 'En ejecución'}, {'id': 2, 'nombre': 'Finalizada'}]
    )

    # Bloque acción
    respuesta = api_client.get('/api/obra/estados')
    cuerpo = respuesta.get_json()
    # Bloque fin: lista entregada
    assert respuesta.status_code == 200
    assert isinstance(cuerpo, list)
    assert len(cuerpo) > 0


# ── CP-AC-OBR-03 ───────────────────────────────────────────────────────────────
# Bloque: Detalle de obra existente
def test_cp_ac_obr_03_obtener_obra_existente(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-OBR-03 · El sistema retorna el detalle de una obra registrada.
    Inicio : GET /api/obra/obtener/10 con sesión activa.
    Fin    : respuesta 200 con {'status':'success', 'data': {...}}.
    """
    from models import model_obra

    # Bloque mock
    monkeypatch.setattr(
        model_obra.ObraModel, 'obtener_por_id',
        lambda self, id_obra: _obra_fake(id_obra)
    )

    # Bloque acción
    respuesta = api_client.get('/api/obra/obtener/10')
    cuerpo = respuesta.get_json()
    # Bloque fin: detalle recibido
    assert respuesta.status_code == 200
    assert cuerpo.get('status') == 'success'


# ── CP-AC-OBR-04 ───────────────────────────────────────────────────────────────
# Bloque: Detalle de obra inexistente
def test_cp_ac_obr_04_obra_inexistente_devuelve_404(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-OBR-04 · El sistema responde 404 cuando la obra no existe.
    Inicio : GET /api/obra/obtener/9999 con sesión activa.
    Fin    : respuesta 404 con {'status':'error'}.
    """
    from models import model_obra

    # Bloque mock: obra no encontrada
    monkeypatch.setattr(
        model_obra.ObraModel, 'obtener_por_id',
        lambda self, id_obra: None
    )

    # Bloque acción
    respuesta = api_client.get('/api/obra/obtener/9999')
    cuerpo = respuesta.get_json()
    # Bloque fin: recurso no encontrado
    assert respuesta.status_code == 404
    assert cuerpo.get('status') == 'error'


# ── CP-AC-OBR-05 ───────────────────────────────────────────────────────────────
# Bloque: Validación de contratación para obra
def test_cp_ac_obr_05_validar_contratacion_existente(api_client, authenticated_permissions, monkeypatch):
    """
    CP-AC-OBR-05 · El sistema confirma que una contratación es válida para obra.
    Inicio : GET /api/obra/validar-contratacion?id=3 con sesión activa.
    Fin    : respuesta 200 con {'valido': True}.
    """
    from models import model_obra

    # Bloque mock: contratación válida
    monkeypatch.setattr(
        model_obra.ObraModel, 'validar_contratacion',
        lambda self, id_cont: {'id': id_cont, 'nombre': 'Contrato ABC'}
    )

    # Bloque acción
    respuesta = api_client.get('/api/obra/validar-contratacion?id=3')
    cuerpo = respuesta.get_json()
    # Bloque fin: validación positiva
    assert respuesta.status_code == 200
    assert cuerpo.get('valido') is True
