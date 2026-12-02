"""Prueba de humo del módulo Reportes Estadísticos.

Comprueba la disponibilidad del panel de reportes estadísticos;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_reportes_estadisticos(client):
    """Verifica que /reportes/reporte-estadistico responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'reportes_estadisticos')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.