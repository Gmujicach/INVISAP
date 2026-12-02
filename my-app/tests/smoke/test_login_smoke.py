"""Prueba de humo del acceso (login) de INVISAP.

Verifica que el formulario de autenticación se sirva correctamente y no
muestre un aviso de sesión inválida cuando se accede sin credenciales.
"""

from app import app


def test_pagina_de_acceso_responde_sin_error_de_servidor():
    """Confirma HTTP 200 en /login y ausencia de aviso de sesión incorrecta."""
    # INICIO: solicitud GET al formulario de acceso.
    response = app.test_client().get('/login')
    # FIN: validación del código de estado y del contenido renderizado.
    assert response.status_code == 200
    assert 'Primero debes iniciar sesión.' not in response.get_data(as_text=True)
    assert f'data-sitekey="{app.config["RECAPTCHA_SITE_KEY"]}"' in response.get_data(as_text=True)