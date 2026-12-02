"""Prueba de humo del módulo Reportes PDF.

Comprueba la disponibilidad del formulario de reportes PDF;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_reportes_pdf(client):
    """Verifica que /reportes/reporte-pdf responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'reportes_pdf')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.