"""Prueba de humo del módulo Maquinaria.

Comprueba la disponibilidad del listado de maquinaria con borrado lógico;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_maquinaria(client):
    """Verifica que /maquinaria responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'maquinaria')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.