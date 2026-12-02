"""Prueba de humo del módulo Proyectos.

Comprueba la disponibilidad de la pantalla de gestión de proyectos;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_proyectos(client):
    """Verifica que /gestionar-proyectos responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'proyectos')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.