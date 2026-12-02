"""Escenario de carga Locust del módulo Solicitudes.

Simula usuarios virtuales que consultan el endpoint JSON de solicitudes para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class SolicitudesLoadUser(ModuleLoadUser):
    """Usuario virtual que solicita el listado JSON de solicitudes."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Solicitudes'
    endpoint = '/api/obtener-solicitudes-json'
    request_description = 'listado JSON de solicitudes'
    # FIN: configuración del escenario de rendimiento.