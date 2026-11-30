"""Escenario de carga Locust del módulo Bitácora.

Simula usuarios virtuales que consultan la bitácora paginada para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class BitacoraLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta la bitácora paginada."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Bitácora'
    endpoint = '/api/obtener-bitacora-json?page=1&per_page=10'
    request_description = 'consulta paginada de bitácora'
    # FIN: configuración del escenario de rendimiento.