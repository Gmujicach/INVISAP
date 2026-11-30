"""Prueba de humo del módulo Publicaciones.

Comprueba la disponibilidad del listado de publicaciones;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_publicaciones(client):
    """Verifica que /lista-publicaciones responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'publicaciones')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.