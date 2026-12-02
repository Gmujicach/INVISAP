"""Escenario de carga Locust del módulo Usuarios.

Simula usuarios virtuales que consultan el detalle de un usuario por ID para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class UsuariosLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta el detalle de un usuario."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Usuarios'
    endpoint = '/api/users/' + os.environ.get('INVISAP_PERF_ID_USUARIO', '1')
    request_description = 'consulta de detalle de usuario'
    # FIN: configuración del escenario de rendimiento.