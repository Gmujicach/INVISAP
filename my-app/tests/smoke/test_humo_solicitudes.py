"""Prueba de humo del módulo Solicitudes.

Comprueba la disponibilidad de la ruta principal del CRUD de solicitudes;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_solicitudes(client):
    """Verifica que /lista-de-solicitudes responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'solicitudes')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.