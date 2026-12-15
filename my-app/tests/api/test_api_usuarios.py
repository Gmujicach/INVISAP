from controllers import UserController
from werkzeug.security import generate_password_hash


def test_api_usuarios_controla_sesion_permiso_y_usuario_inexistente(
    client,
    api_client,
    monkeypatch,
):
    assert client.get('/api/users/9').status_code == 401
    monkeypatch.setattr(UserController.user_model, 'buscar_por_id', lambda user_id: None)

    respuesta = api_client.get('/api/users/9')

    assert respuesta.status_code == 404
    assert respuesta.get_json() == {
        'ok': False,
        'mensaje': 'El usuario no existe.',
    }


def test_actualizar_usuario_devuelve_mensaje_de_exito_o_error(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 1
        datos['rol'] = 'Super Usuario'

    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Usuario'},
    )
    monkeypatch.setattr(
        UserController,
        '_validar_rol_asignable',
        lambda rol: (rol, None, None),
    )
    monkeypatch.setattr(
        UserController.BitacoraService,
        'registrar_accion',
        lambda *args, **kwargs: None,
    )

    datos_usuario = {
        'id_user': '9',
        'nombre': 'Usuario de prueba',
        'correo': 'usuario@example.test',
        'cedula_usuario': '12345678',
        'rol': 'Usuario',
    }

    monkeypatch.setattr(UserController.user_model, 'actualizar', lambda *args: True)
    exito = api_client.post(
        '/users/update',
        data=datos_usuario,
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )
    assert exito.status_code == 200
    assert exito.get_json() == {
        'success': True,
        'message': 'Usuario actualizado correctamente.',
        'redirect': '/users',
    }

    monkeypatch.setattr(UserController.user_model, 'actualizar', lambda *args: False)
    error = api_client.post(
        '/users/update',
        data=datos_usuario,
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )
    assert error.status_code == 400
    assert error.get_json() == {
        'success': False,
        'message': 'Error al actualizar el usuario.',
    }


def test_administrador_puede_restablecer_clave_con_autorizacion_elevada(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 2
        datos['rol'] = 'Administrador'

    usuario_actualizado = {}
    acciones_bitacora = []
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Usuario'},
    )
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id_con_contrasena',
        lambda user_id: {'contrasena': generate_password_hash('AdminClave1!')},
    )
    monkeypatch.setattr(
        UserController,
        '_validar_rol_asignable',
        lambda rol: (rol, None, None),
    )
    monkeypatch.setattr(
        UserController.user_model,
        'actualizar',
        lambda *args: usuario_actualizado.update(args=args) or True,
    )
    monkeypatch.setattr(
        UserController.BitacoraService,
        'registrar_accion',
        lambda *args, **kwargs: acciones_bitacora.append(args),
    )

    respuesta = api_client.post(
        '/users/update',
        data={
            'id_user': '9',
            'nombre': 'Usuario de prueba',
            'correo': 'usuario@example.test',
            'cedula_usuario': '12345678',
            'rol': 'Usuario',
            'pass_user': 'NuevaClave1!',
            'password_actual': 'AdminClave1!',
            'restablecimiento_privilegiado': '1',
        },
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 200
    assert respuesta.get_json()['success'] is True
    assert usuario_actualizado['args'][0] == 9
    assert usuario_actualizado['args'][-1] == 'NuevaClave1!'
    assert 'Restableció la contraseña' in acciones_bitacora[0][3]


def test_actualizar_usuario_rechaza_id_no_entero(api_client, monkeypatch):
    buscar_usuario = []
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: buscar_usuario.append(user_id),
    )

    respuesta = api_client.post(
        '/users/update',
        data={'id_user': 'prueba3'},
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json() == {
        'success': False,
        'message': 'ID de usuario debe ser un entero positivo.',
    }
    assert buscar_usuario == []


def test_administrador_no_puede_cambiar_clave_sin_opcion_privilegiada(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 2
        datos['rol'] = 'Administrador'

    llamada_actualizar = []
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Usuario'},
    )
    monkeypatch.setattr(
        UserController.user_model,
        'actualizar',
        lambda *args: llamada_actualizar.append(args) or True,
    )

    respuesta = api_client.post(
        '/users/update',
        data={
            'id_user': '9',
            'nombre': 'Usuario de prueba',
            'correo': 'usuario@example.test',
            'cedula_usuario': '12345678',
            'rol': 'Usuario',
            'pass_user': 'NuevaClave1!',
        },
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 403
    assert llamada_actualizar == []


def test_usuario_no_puede_activar_autorizacion_privilegiada_por_su_cuenta(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 3
        datos['rol'] = 'Usuario'

    llamada_actualizar = []
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Usuario'},
    )
    monkeypatch.setattr(
        UserController.user_model,
        'actualizar',
        lambda *args: llamada_actualizar.append(args) or True,
    )

    respuesta = api_client.post(
        '/users/update',
        data={
            'id_user': '9',
            'nombre': 'Usuario de prueba',
            'correo': 'usuario@example.test',
            'cedula_usuario': '12345678',
            'rol': 'Usuario',
            'pass_user': 'NuevaClave1!',
            'password_actual': 'ClaveUsuario1!',
            'restablecimiento_privilegiado': '1',
        },
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 403
    assert llamada_actualizar == []


def test_administrador_no_puede_restablecer_clave_con_password_actual_incorrecta(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 2
        datos['rol'] = 'Administrador'

    llamada_actualizar = []
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Usuario'},
    )
    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id_con_contrasena',
        lambda user_id: {'contrasena': generate_password_hash('AdminClave1!')},
    )
    monkeypatch.setattr(
        UserController,
        '_validar_rol_asignable',
        lambda rol: (rol, None, None),
    )
    monkeypatch.setattr(
        UserController.user_model,
        'actualizar',
        lambda *args: llamada_actualizar.append(args) or True,
    )

    respuesta = api_client.post(
        '/users/update',
        data={
            'id_user': '9',
            'nombre': 'Usuario de prueba',
            'correo': 'usuario@example.test',
            'cedula_usuario': '12345678',
            'rol': 'Usuario',
            'pass_user': 'NuevaClave1!',
            'password_actual': 'NoEsLaClave1!',
            'restablecimiento_privilegiado': '1',
        },
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 401
    assert llamada_actualizar == []


def test_administrador_no_puede_restablecer_clave_del_super_usuario(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 2
        datos['rol'] = 'Administrador'

    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id',
        lambda user_id: {'rol': 'Super Usuario'},
    )

    respuesta = api_client.post(
        '/users/update',
        data={
            'id_user': '1',
            'nombre': 'Super Usuario',
            'correo': 'super@example.test',
            'cedula_usuario': '12345678',
            'rol': 'Super Usuario',
            'pass_user': 'NuevaClave1!',
            'restablecimiento_privilegiado': '1',
        },
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert respuesta.status_code == 403


def test_verificar_password_admite_administrador_con_permiso_de_edicion(
    api_client, monkeypatch
):
    with api_client.session_transaction() as datos:
        datos['id'] = 2
        datos['rol'] = 'Administrador'

    monkeypatch.setattr(
        UserController.user_model,
        'buscar_por_id_con_contrasena',
        lambda user_id: {'contrasena': generate_password_hash('AdminClave1!')},
    )

    respuesta = api_client.post(
        '/api/users/verify-password',
        json={'password': 'AdminClave1!'},
    )

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {'success': True}
