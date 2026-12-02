"""Escenario de carga Locust del módulo Obras.

Simula usuarios virtuales que consultan los estados de obra en JSON para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class ObrasLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta los estados de obra."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Obras'
    endpoint = '/api/obra/estados'
    request_description = 'consulta JSON de estados de obra'
    # FIN: configuración del escenario de rendimiento.