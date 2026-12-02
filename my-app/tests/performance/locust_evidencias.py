"""Escenario de carga Locust del módulo Evidencias.

Simula usuarios virtuales que validan la existencia de una evidencia por ID
para medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class EvidenciasLoadUser(ModuleLoadUser):
    """Usuario virtual que valida la existencia de una evidencia."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Evidencias'
    endpoint = '/api/evidencias/validar/' + os.environ.get('INVISAP_PERF_ID_EVIDENCIA', '1')
    request_description = 'validación de existencia de evidencia'
    # FIN: configuración del escenario de rendimiento.