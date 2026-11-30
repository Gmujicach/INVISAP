"""Prueba de humo del módulo Empresa.

Comprueba la disponibilidad del listado de empresas y sus requisitos legales;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_empresa(client):
    """Verifica que /lista-empresas responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'empresa')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.