"""
PRUEBAS DE ACEPTACIÓN - ENFOQUE: AUDITORÍA Y CONTROL DE ACCESO
==============================================================
Objetivo del video (≈1 minuto): demostrar que el sistema cumple criterios
de aceptación de auditoría. Cada prueba es un "caso de aceptación" (CA) y
ejecuta en milisegundos, sin tocar la base de datos real.

Narración sugerida: leer el comentario de cada prueba y luego mostrar el
resultado que imprime pytest (APROBADA / passed).
"""

from models.model_bitacora import BitacoraModel
from services.filtros_service import FiltrosQueryBuilder


# ---------------------------------------------------------------
# CA-01  CONTROL DE ACCESO
# Qué hace: solicita un endpoint protegido SIN sesión iniciada.
# Criterio de aceptación: el sistema debe responder 401 (No autorizado)
# y bloquear el acceso. Es la barrera perimetral que audita todo acceso.
# ---------------------------------------------------------------
def test_ca01_acceso_no_autenticado_es_rechazado(client):
    respuesta = client.get('/api/users/9')

    # 401 = petición válida pero sin credenciales: acceso denegado.
    assert respuesta.status_code == 401


# ---------------------------------------------------------------
# CA-02  TRAZABILIDAD / INTEGRIDAD DE LA BITÁCORA
# Qué hace: verifica que el modelo de bitácora (registro de auditoría)
# acepte texto válido y normalice entradas, y que rechace payloads
# maliciosos (XSS) o caracteres no permitidos.
# Criterio: la bitácora es la evidencia de auditoría; debe ser íntegra.
# ---------------------------------------------------------------
def test_ca02_bitacora_valida_y_sanitiza_entradas():
    # Texto legítimo de auditoría: se acepta.
    assert BitacoraModel._BitacoraModel__es_texto_valido('Solicitud registrada') is True

    # Payload XSS: se rechaza (no se registra código malicioso).
    assert BitacoraModel._BitacoraModel__es_texto_valido('<script>') is False

    # Usuario con correo (carácter @ no permitido): se rechaza.
    assert BitacoraModel._BitacoraModel__es_usuario_valido('usuario@ejemplo.com') is False


# ---------------------------------------------------------------
# CA-03  INTEGRIDAD DE DATOS / INYECCIÓN SQL
# Qué hace: intenta inyectar un identificador SQL malicioso
# ("nombre OR 1=1") en el constructor de filtros.
# Criterio: el constructor debe LANZAR ValueError y rechazar el
# identificador no confiable (defensa contra SQL injection).
# ---------------------------------------------------------------
def test_ca03_rechaza_inyeccion_sql_en_filtros():
    constructor = FiltrosQueryBuilder('empleados', 'e')

    # Un identificador con inyección no mapeado: debe fallar de forma controlada.
    try:
        constructor.add_where('e.nombre OR 1=1', 'LIKE', 'x')
    except ValueError:
        return  # Criterio cumplido: la amenaza fue bloqueada.

    # Si no lanzó excepción, el control de seguridad falló.
    raise AssertionError('No se rechazó el identificador SQL inyectado')


# ---------------------------------------------------------------
# CA-04  AUTORIZACIÓN / FLUJO AUTENTICADO (HAPPY PATH)
# Qué hace: con una sesión autenticada válida, consulta un endpoint
# de auditoría (bitácora JSON) y espera HTTP 200 con su carga útil.
# Criterio: el usuario autorizado obtiene la información auditada.
# ---------------------------------------------------------------
def test_ca04_usuario_autorizado_consulta_bitacora(api_client, monkeypatch):
    from controllers import funciones_bitacora

    # Simula la capa de datos para no depender de la BD real.
    monkeypatch.setattr(
        funciones_bitacora,
        'filtrar_bitacora',
        lambda **kwargs: {'registros': [{'id': 1}], 'total': 1},
    )

    respuesta = api_client.get('/api/obtener-bitacora-json')

    # 200 = OK: el flujo autenticado entrega la traza de auditoría.
    assert respuesta.status_code == 200
    assert respuesta.get_json() == {'registros': [{'id': 1}], 'total': 1}