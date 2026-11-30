"""Prueba de humo del módulo Gravedad de Obra.

Comprueba la disponibilidad de la pantalla de gestión de gravedad;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_gravedad_obra(client):
    """Verifica que /gestionar-gravedad responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'gravedad_obra')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.