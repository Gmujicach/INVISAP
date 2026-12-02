"""Prueba de humo del módulo Informe de Avance de Obra.

Comprueba la disponibilidad del listado de informes de avance;
es una verificación de arranque, no una prueba funcional.
"""

from tests.smoke.smoke_routes import smoke_module


def test_humo_informe_avance(client):
    """Verifica que /inf_avance_obra responda sin error interno."""
    # INICIO: emisión de la solicitud HTTP a la ruta principal.
    smoke_module(client, 'informe_avance')
    # FIN: la aserción de disponibilidad (no 404/500) vive en smoke_module.