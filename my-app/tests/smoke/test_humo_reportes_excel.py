"""Prueba de humo del módulo Reportes Excel.

Comprueba la disponibilidad del formulario de reportes Excel;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_reportes_excel(client):
    """Verifica que /reportes/reporte-excel responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'reportes_excel')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.