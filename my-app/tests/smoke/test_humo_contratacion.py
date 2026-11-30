"""Prueba de humo del módulo Contratación.

Comprueba la disponibilidad del listado de contrataciones;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_contratacion(client):
    """Verifica que /contrataciones responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'contratacion')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.