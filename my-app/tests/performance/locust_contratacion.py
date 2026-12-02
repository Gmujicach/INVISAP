"""Escenario de carga Locust del módulo Contratación.

Simula usuarios virtuales que consultan empresas JSON para contrataciones, con
el fin de medir disponibilidad y tiempo de respuesta bajo concurrencia.
"""

from locust_common import ModuleLoadUser


class ContratacionLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta empresas JSON para contrataciones."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Contratación'
    endpoint = '/api/obtener-empresas-json'
    request_description = 'consulta JSON de empresas para contrataciones'
    # FIN: configuración del escenario de rendimiento.