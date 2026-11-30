"""Escenario de carga Locust del módulo Publicaciones.

Simula usuarios virtuales que validan el informe asociado a una publicación
para medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class PublicacionesLoadUser(ModuleLoadUser):
    """Usuario virtual que valida el informe de una publicación."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Publicaciones'
    endpoint = (
        '/api/publicaciones/validar-informe/'
        + os.environ.get('INVISAP_PERF_ID_INFORME', '1')
    )
    request_description = 'validación de informe para publicación'
    # FIN: configuración del escenario de rendimiento.