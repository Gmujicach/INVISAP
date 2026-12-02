"""Escenario de carga Locust del módulo Administración de Respaldos.

Simula usuarios virtuales que consultan el listado JSON de respaldos
existentes para medir disponibilidad y tiempo de respuesta bajo concurrencia.
"""

from locust_common import ModuleLoadUser


class AdministracionRespaldosLoadUser(ModuleLoadUser):
    """Usuario virtual que solicita el listado JSON de respaldos."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Administración de Respaldos'
    endpoint = '/respaldo/api/listar-json'
    request_description = 'listado JSON de respaldos existentes'
    # FIN: configuración del escenario de rendimiento.