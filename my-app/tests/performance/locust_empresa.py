"""Escenario de carga Locust del módulo Empresa.

Simula usuarios virtuales que consultan una empresa por RIF para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class EmpresaLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta una empresa por su RIF."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Empresa'
    endpoint = '/api/empresas/' + os.environ.get('INVISAP_PERF_EMPRESA_RIF', 'J-00000000-0')
    request_description = 'consulta de empresa por RIF'
    # FIN: configuración del escenario de rendimiento.