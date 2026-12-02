"""Prueba de humo del módulo Prioridad.

Comprueba la disponibilidad de la pantalla de priorización asistida;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_prioridad(client):
    """Verifica que /gestionar-prioridad responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'prioridad')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.