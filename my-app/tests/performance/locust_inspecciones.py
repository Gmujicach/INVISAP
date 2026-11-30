"""Escenario de carga Locust del módulo Inspecciones.

Simula usuarios virtuales que consultan inspectores disponibles para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class InspeccionesLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta los inspectores disponibles."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Inspecciones'
    endpoint = '/inspecciones/api/inspectores/listar'
    request_description = 'consulta de inspectores disponibles'
    # FIN: configuración del escenario de rendimiento.