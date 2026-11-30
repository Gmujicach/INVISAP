"""Escenario de carga Locust del módulo Reportes PDF.

Simula usuarios virtuales que cargan el formulario de reportes PDF sin exportar
el archivo, para medir disponibilidad y tiempo de respuesta bajo concurrencia.
"""

from locust_common import ModuleLoadUser


class ReportesPdfLoadUser(ModuleLoadUser):
    """Usuario virtual que carga el formulario de reportes PDF."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Reportes PDF'
    endpoint = '/reportes/reporte-pdf'
    request_description = 'carga del formulario de reportes PDF sin exportar'
    # FIN: configuración del escenario de rendimiento.