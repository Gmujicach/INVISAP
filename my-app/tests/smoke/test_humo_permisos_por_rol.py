"""Prueba de humo del módulo Permisos por Rol.

Comprueba la disponibilidad de la pantalla de roles y permisos CRUD;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_permisos_por_rol(client):
    """Verifica que /gestionar-permisos responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'permisos_por_rol')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.