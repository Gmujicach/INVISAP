"""Escenario de carga Locust del módulo Reportes Excel.

Simula usuarios virtuales que cargan el formulario de reportes Excel sin exportar
el archivo, para medir disponibilidad y tiempo de respuesta bajo concurrencia.
"""

from locust_common import ModuleLoadUser


class ReportesExcelLoadUser(ModuleLoadUser):
    """Usuario virtual que carga el formulario de reportes Excel."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Reportes Excel'
    endpoint = '/reportes/reporte-excel'
    request_description = 'carga del formulario de reportes Excel sin exportar'
    # FIN: configuración del escenario de rendimiento.