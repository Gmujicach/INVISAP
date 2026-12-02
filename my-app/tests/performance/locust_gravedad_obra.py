"""Escenario de carga Locust del módulo Gravedad de Obra.

Simula usuarios virtuales que consultan el listado JSON de gravedades para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class GravedadObraLoadUser(ModuleLoadUser):
    """Usuario virtual que solicita el listado JSON de gravedades."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Gravedad de Obra'
    endpoint = '/api/gravedad/listar'
    request_description = 'listado JSON de gravedades'
    # FIN: configuración del escenario de rendimiento.