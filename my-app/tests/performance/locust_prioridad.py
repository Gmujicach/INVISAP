"""Escenario de carga Locust del módulo Prioridad.

Simula usuarios virtuales que consultan prioridades paginadas y ordenadas para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class PrioridadLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta prioridades paginadas y ordenadas."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Prioridad'
    endpoint = '/api/prioridad/listar?page=1&per_page=10&riesgo=ALL&orden=rango_asc'
    request_description = 'consulta paginada y ordenada de prioridades'
    # FIN: configuración del escenario de rendimiento.