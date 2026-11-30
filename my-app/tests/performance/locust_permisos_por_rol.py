"""Escenario de carga Locust del módulo Permisos por Rol.

Simula usuarios virtuales que consultan los permisos asignados a un rol para
medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

import os

from locust_common import ModuleLoadUser


class PermisosPorRolLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta los permisos asignados a un rol."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Permisos por Rol'
    endpoint = (
        '/api/seguridad/permisos/obtener/'
        + os.environ.get('INVISAP_PERF_ID_ROL', '1')
    )
    request_description = 'consulta JSON de permisos asignados a un rol'
    # FIN: configuración del escenario de rendimiento.