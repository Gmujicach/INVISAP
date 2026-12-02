"""Escenario de carga Locust del módulo Proyectos.

Simula usuarios virtuales que validan un código de proyecto para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class ProyectosLoadUser(ModuleLoadUser):
    """Usuario virtual que valida el código de un proyecto."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Proyectos'
    endpoint = (
        '/api/proyecto/validar-codigo/'
        + os.environ.get('INVISAP_PERF_CODIGO_PROYECTO', 'PERF-TEST')
    )
    request_description = 'validación de código de proyecto'
    # FIN: configuración del escenario de rendimiento.