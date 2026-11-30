"""Escenario de carga Locust del módulo Notificaciones.

Simula usuarios virtuales que consultan la lista de notificaciones para medir
disponibilidad y tiempo de respuesta bajo concurrencia controlada.
"""

from locust_common import ModuleLoadUser


class NotificacionesLoadUser(ModuleLoadUser):
    """Usuario virtual que consulta la lista de notificaciones."""

    # INICIO: definición del endpoint y la descripción del escenario.
    module_name = 'Notificaciones'
    endpoint = '/notificaciones/lista'
    request_description = 'consulta de lista de notificaciones'
    # FIN: configuración del escenario de rendimiento.