"""Prueba de humo del módulo Evidencias.

Comprueba la disponibilidad del listado de evidencias de carga múltiple;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_evidencias(client):
    """Verifica que /evidencias/listar responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'evidencias')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.