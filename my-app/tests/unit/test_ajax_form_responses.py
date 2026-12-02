from flask import Response, flash, redirect

from app import app, responder_envios_ajax


def _convertir_respuesta(response):
    with app.test_request_context(
        '/prueba',
        method='POST',
        headers={'X-Requested-With': 'XMLHttpRequest'},
    ):
        return responder_envios_ajax(response)


def test_ajax_redirect_con_mensaje_exitoso_se_convierte_a_json():
    with app.test_request_context(
        '/prueba',
        method='POST',
        headers={'X-Requested-With': 'XMLHttpRequest'},
    ):
        flash('Registro guardado.', 'success')
        response = responder_envios_ajax(app.make_response(redirect('/listado')))

    assert response.status_code == 200
    assert response.get_json() == {
        'success': True,
        'message': 'Registro guardado.',
        'category': 'success',
        'redirect_url': '/listado',
    }


def test_ajax_respuesta_con_error_se_convierte_a_json_sin_redireccion():
    with app.test_request_context(
        '/prueba',
        method='POST',
        headers={'X-Requested-With': 'XMLHttpRequest'},
    ):
        flash('Corrige los datos.', 'error')
        response = responder_envios_ajax(app.make_response(redirect('/formulario')))

    assert response.status_code == 400
    assert response.get_json() == {
        'success': False,
        'message': 'Corrige los datos.',
        'category': 'error',
        'redirect_url': None,
    }


def test_ajax_no_convierte_respuestas_de_archivos():
    archivo = Response(b'pdf', mimetype='application/pdf')

    assert _convertir_respuesta(archivo) is archivo
