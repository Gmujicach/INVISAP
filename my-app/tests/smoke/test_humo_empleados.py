"""Prueba de humo del módulo Empleados.

Comprueba la disponibilidad del listado de empleados con borrado lógico;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_empleados(client):
    """Verifica que /empleados/ responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'empleados')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.