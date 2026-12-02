"""Prueba de humo del módulo Inspecciones.

Comprueba la disponibilidad del listado de inspecciones;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_inspecciones(client):
    """Verifica que /inspecciones/ responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'inspecciones')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.