from flask import session

from app import app as flask_app
from controllers import controller_respaldo


def test_api_respaldos_requiere_sesion_y_lista_registros(client, api_client, monkeypatch):
    assert client.get('/respaldo/api/listar-json').status_code == 401
    monkeypatch.setattr(controller_respaldo.modelo_respaldo, 'listar_respaldos', lambda: [])

    respuesta = api_client.get('/respaldo/api/listar-json')

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {'status': 'success', 'respaldos': []}


def test_exportar_seguridad_y_restaurar_requieren_rol_administrativo():
    with flask_app.test_request_context(
        '/respaldo/exportar', method='POST', data={'base_datos': 'seguridad'}
    ):
        session['conectado'] = True
        session['rol'] = 'Usuario'
        respuesta, estado = controller_respaldo.exportar_respaldo()
        assert estado == 403
        assert 'Solo un administrador' in respuesta.get_json()['message']

    with flask_app.test_request_context('/respaldo/importar', method='POST'):
        session['conectado'] = True
        session['rol'] = 'Usuario'
        respuesta, estado = controller_respaldo.importar_respaldo()
        assert estado == 403
        assert 'Solo un administrador' in respuesta.get_json()['message']


def test_archivos_de_respaldo_no_se_exponen_por_la_ruta_static(client):
    respuesta = client.get('/static/respaldos_bd/invilara_seguridad.sql')

    assert respuesta.status_code == 404
