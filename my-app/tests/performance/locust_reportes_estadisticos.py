"""Escenario de carga Locust del módulo Reportes Estadísticos.

Simula usuarios virtuales que consultan datos estadísticos agrupados por día
para medir disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class ReportesEstadisticosLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta estadísticas agrupadas por día."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Reportes Estadísticos'
    endpoint = '/reporte-estadistico/data?tipo_reporte=solicitudes&agrupacion=dia'
    request_description = 'consulta estadística agrupada por día'
    # FIN: configuración del escenario de rendimiento.