"""Escenario de carga Locust del módulo Informe de Avance de Obra.

Simula usuarios virtuales que consultan el listado JSON de informes de avance
para medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class InformeAvanceLoadUser(ModuleLoadUser):
    """Usuario virtual que solicita el listado JSON de informes de avance."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Informe de Avance de Obra'
    endpoint = '/api/informes/listar-json'
    request_description = 'listado JSON de informes de avance'
    # FIN: configuración del escenario de rendimiento.