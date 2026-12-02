"""Prueba de humo del módulo Administración de Respaldos.

Comprueba la disponibilidad del listado de respaldos y restauración;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_administracion_respaldos(client):
    """Verifica que /respaldo/ responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'administracion_respaldos')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.