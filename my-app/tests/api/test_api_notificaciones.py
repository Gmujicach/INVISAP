from models.model_notificacion import NotificacionModel


def test_refresco_periodico_de_notificaciones_no_supera_cuota_por_ip(
    client, monkeypatch
):
    monkeypatch.setattr(NotificacionModel, 'listar', lambda self, uid, limit=20: [])
    monkeypatch.setattr(NotificacionModel, 'contar_no_leidas', lambda self, uid: 0)

    with client.session_transaction() as datos:
        datos['conectado'] = True
        datos['id'] = 'usuario-prueba-polling'

    respuestas = [
        client.get('/notificaciones/lista')
        for _ in range(121)
    ]

    assert all(respuesta.status_code == 200 for respuesta in respuestas)
