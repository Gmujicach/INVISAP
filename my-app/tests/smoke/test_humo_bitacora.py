"""Prueba de humo del módulo Bitácora.

Comprueba la disponibilidad del registro de auditoría de solo lectura;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_bitacora(client):
    """Verifica que /bitacora responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'bitacora')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.