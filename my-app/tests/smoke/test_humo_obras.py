"""Prueba de humo del módulo Obras.

Comprueba la disponibilidad de la pantalla de gestión de obras;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_obras(client):
    """Verifica que /gestionar-obras responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'obras')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.