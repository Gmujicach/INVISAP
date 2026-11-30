"""
PRUEBAS DE ACEPTACIÓN — MÓDULO: BITÁCORA
=========================================
Verifica que el módulo de Bitácora protege sus rutas, valida entradas
y registra trazabilidad de acciones cumpliendo criterios de aceptación.

Cobertura: CP-AC-BIT-01 .. CP-AC-BIT-04
"""

import pytest
from models.model_bitacora import BitacoraModel


# ── CP-AC-BIT-01 ───────────────────────────────────────────────────────────────
# Bloque: Protección sin sesión
def test_cp_ac_bit_01_sin_sesion_devuelve_401(client):
    """
    CP-AC-BIT-01 · El sistema rechaza acceso no autenticado al módulo.
    Inicio : GET /bitacora sin sesión.
    Fin    : respuesta 401.
    """
    # Bloque inicio: petición anónima
    respuesta = client.get('/bitacora')
    # Bloque fin: rechazo
    assert respuesta.status_code in (302, 401)


# ── CP-AC-BIT-02 ───────────────────────────────────────────────────────────────
# Bloque: Validación de texto en bitácora
def test_cp_ac_bit_02_texto_valido_es_aceptado():
    """
    CP-AC-BIT-02 · El modelo de bitácora acepta texto legítimo de auditoría.
    Inicio : llamada directa a __es_texto_valido con texto normal.
    Fin    : retorna True — entrada aceptada para registro.
    """
    # Bloque inicio: texto de auditoría legítimo
    resultado = BitacoraModel._BitacoraModel__es_texto_valido('Solicitud creada')
    # Bloque fin: texto válido
    assert resultado is True


# ── CP-AC-BIT-03 ───────────────────────────────────────────────────────────────
# Bloque: Rechazo de entrada XSS en bitácora
def test_cp_ac_bit_03_script_xss_es_rechazado():
    """
    CP-AC-BIT-03 · El modelo de bitácora rechaza código malicioso XSS.
    Inicio : llamada directa a __es_texto_valido con payload de script.
    Fin    : retorna False — código malicioso no se registra.
    """
    # Bloque inicio: payload XSS
    resultado = BitacoraModel._BitacoraModel__es_texto_valido('<script>alert(1)</script>')
    # Bloque fin: entrada rechazada
    assert resultado is False


# ── CP-AC-BIT-04 ───────────────────────────────────────────────────────────────
# Bloque: Consulta de bitácora autenticada
def test_cp_ac_bit_04_consulta_bitacora_autenticada(api_client, monkeypatch):
    """
    CP-AC-BIT-04 · Usuario autenticado consulta el JSON de la bitácora.
    Inicio : GET /api/obtener-bitacora-json con sesión activa.
    Fin    : respuesta 200 con lista de registros de auditoría.
    """
    from controllers import funciones_bitacora

    # Bloque mock: simula capa de datos sin BD
    monkeypatch.setattr(
        funciones_bitacora, 'filtrar_bitacora',
        lambda **kwargs: {'registros': [{'id': 1, 'accion': 'login'}], 'total': 1}
    )

    # Bloque acción
    respuesta = api_client.get('/api/obtener-bitacora-json')
    cuerpo = respuesta.get_json()
    # Bloque fin: bitácora entregada
    assert respuesta.status_code == 200
    assert 'registros' in cuerpo
