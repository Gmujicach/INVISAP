"""Escenario de carga Locust del módulo Maquinaria.

Simula usuarios virtuales que consultan el listado paginado de maquinaria para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class MaquinariaLoadUser(ModuleLoadUser):
    """Usuario virtual que solicita el listado paginado de maquinaria."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Maquinaria'
    endpoint = '/api/maquinaria/listar?page=1&per_page=10'
    request_description = 'listado paginado de maquinaria'
    # FIN: configuración del escenario de rendimiento.