# Importandopaquetes desde flask
from flask import session, flash

# Importando conexion a BD
from conexion.conexionBD import ConexionBD
# Para  validar contraseña
from werkzeug.security import check_password_hash

import re
# Para encriptar contraseña generate_password_hash
from werkzeug.security import generate_password_hash
# Para subir y renombrar la imagen de avatar
from werkzeug.utils import secure_filename
import os
import uuid
import json
import urllib.parse
import urllib.request
from urllib.parse import urlparse

# Claves de seguridad locales (reCAPTCHA) almacenadas en archivo propio
from claveApi import RECAPTCHA_SECRET_KEY, RECAPTCHA_VERIFY_URL

# Permite omitir reCAPTCHA en entornos de desarrollo/pruebas locales.
# Actívalo añadiendo SKIP_RECAPTCHA=true en el archivo .env.
# NUNCA establecer en producción.
SKIP_RECAPTCHA = os.getenv('SKIP_RECAPTCHA', 'false').lower() == 'true'

from services.bitacora_service import BitacoraService
from services.cedula_service import normalizar_cedula

# Regex de correo
EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
_PROFILE_COLUMNS = {'nombre': 'nombre', 'correo': 'correo', 'avatar': 'avatar'}

# Regex: 8-12 caracteres, letras y al menos un símbolo especial.
PASSWORD_REGEX = r'^(?=.*[A-Za-zÁÉÍÓÚáéíóúÑñ])(?=.*[^A-Za-z0-9ÁÉÍÓÚáéíóúÑñ]).{8,12}$'


class _LoginDatabase(ConexionBD):
    """Acceso heredado a la base de datos para este módulo."""


# ============================================
# VERIFICACIÓN DE Google reCAPTCHA (sin dependencias externas)
# El token lo genera el widget en el frontend; aquí se valida
# contra los servidores de Google usando la clave secreta.
# ============================================
def _validar_url_recaptcha(url):
    """Valida que la URL use solo esquemas permitidos (http/https)."""
    try:
        parsed = urlparse(url)
        return parsed.scheme in ('http', 'https')
    except Exception:
        return False


def verificar_recaptcha(token):
    """Valida el token g-recaptcha-response. Retorna (bool, mensaje)."""
    # Bypass para desarrollo local — activar con SKIP_RECAPTCHA=true en .env
    if SKIP_RECAPTCHA:
        return True, 'OK'
    if not token:
        return False, 'Debes completar el desafío reCAPTCHA (marca "No soy un robot").'
    if not RECAPTCHA_SECRET_KEY:
        return False, 'La verificación reCAPTCHA no está configurada.'
    if not _validar_url_recaptcha(RECAPTCHA_VERIFY_URL):
        return False, 'URL de verificación reCAPTCHA inválida.'

    data = urllib.parse.urlencode({
        'secret': RECAPTCHA_SECRET_KEY,
        'response': token
    }).encode('utf-8')
    req = urllib.request.Request(
        RECAPTCHA_VERIFY_URL,
        data=data,
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            resultado = json.loads(resp.read().decode('utf-8'))
    except (OSError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        return False, 'No se pudo validar reCAPTCHA. Inténtalo de nuevo más tarde.'

    if isinstance(resultado, dict) and resultado.get('success'):
        return True, 'OK'
    return False, 'La verificación reCAPTCHA falló. Inténtalo de nuevo.'

def recibeInsertRegisterUser(nombre, correo, pass_user, cedula, rol='Usuario'):
    if not re.match(PASSWORD_REGEX, pass_user):
        flash('La contraseña no cumple con el formato requerido (8-12 caracteres, letras y símbolos).', 'error')
        return False
    try:
        cedula = normalizar_cedula(cedula)
    except ValueError as error:
        flash(str(error), 'error')
        return False

    respuestaValidar = validarDataRegisterLogin(nombre, correo, pass_user, cedula)
    if (respuestaValidar):
        nueva_password = generate_password_hash(pass_user)
        try:
            conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
            mycursor = conexion_MySQLdb.cursor()
            try:
                sql = "INSERT INTO usuarios (nombre, correo, contrasena, cedula_usuario, rol) VALUES (%s, %s, %s, %s, %s)"
                valores = (nombre, correo, nueva_password, cedula, rol)
                mycursor.execute(sql, valores)
                conexion_MySQLdb.commit()
                resultado_insert = mycursor.rowcount
                if resultado_insert:
                    BitacoraService.registrar_accion(
                        session, 'Usuarios', 'CREAR',
                        f'Registró una nueva cuenta de usuario: {correo}'
                    )
                return resultado_insert
            finally:
                mycursor.close()
                conexion_MySQLdb.close()
        except Exception as e:
            print(f"Error en el Insert usuarios: {e}")
            return 0
    else:
        return False


# Validando la data del Registros para el login
def validarDataRegisterLogin(nombre, correo, pass_user, cedula):
    try:
        cedula = normalizar_cedula(cedula)
    except ValueError as error:
        flash(str(error), 'error')
        return False
    try:
        conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion_MySQLdb.cursor(dictionary=True)
        try:
            querySQL = "SELECT id_usuarios FROM usuarios WHERE correo = %s OR cedula_usuario = %s"
            cursor.execute(querySQL, (correo, cedula))
            userBD = cursor.fetchone()  # Obtener la primera fila de resultados

            if userBD is not None:
                flash('el registro no fue procesado ya existe la cuenta', 'error')
                return False
            elif not re.match(r'[^@]+@[^@]+\.[^@]+', correo):
                flash('el Correo es invalido', 'error')
                return False
            elif not nombre or not correo or not pass_user or not cedula:
                flash('por favor llene los campos del formulario.', 'error')
                return False
            else:
                # La cuenta no existe y los datos del formulario son válidos, puedo realizar el Insert
                return True
        finally:
            cursor.close()
            conexion_MySQLdb.close()
    except Exception as e:
        print(f"Error en validarDataRegisterLogin : {e}")
        return False

def verificar_credenciales(correo, contrasena):
    """Verifica las credenciales y retorna el usuario o None."""
    try:
        conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion_MySQLdb.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM usuarios WHERE correo = %s LIMIT 1", (correo,))
            usuario = cursor.fetchone()
            if usuario and check_password_hash(usuario['contrasena'], contrasena):
                return usuario
            return None
        finally:
            cursor.close()
            conexion_MySQLdb.close()
    except Exception as e:
        print(f"Error en verificar_credenciales: {e}")
        return None


def info_perfil_session():
    try:
        conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion_MySQLdb.cursor(dictionary=True)
        try:
            querySQL = "SELECT nombre, correo, avatar FROM usuarios WHERE id_usuarios = %s"
            cursor.execute(querySQL, (session['id'],))
            info_perfil = cursor.fetchone()
            # Retornar como lista para compatibilidad con template
            if info_perfil:
                if not info_perfil.get('avatar'):
                    info_perfil['avatar'] = 'assets/img/avatars/1.png'
                return [info_perfil]
            return []
        finally:
            cursor.close()
            conexion_MySQLdb.close()
    except Exception as e:
        print(f"Error en info_perfil_session : {e}")
        return []


def procesar_update_perfil(data_form):
    # Extraer datos del diccionario data_form
    id_user = session['id']
    name_surname = data_form['name_surname']
    email_user = data_form['email_user']
    pass_actual = data_form['pass_actual']
    new_pass_user = data_form['new_pass_user']
    repetir_pass_user = data_form['repetir_pass_user']

    if not pass_actual or not email_user:
        return 3

    conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
    cursor = conexion_MySQLdb.cursor(dictionary=True)
    try:
        querySQL = """SELECT * FROM usuarios WHERE correo = %s LIMIT 1"""
        cursor.execute(querySQL, (email_user,))
        account = cursor.fetchone()
        if account:
            if check_password_hash(account['contrasena'], pass_actual):
                # Verificar si new_pass_user y repetir_pass_user están vacías
                if not new_pass_user or not repetir_pass_user:
                    return updatePefilSinPass(id_user, name_surname)
                else:
                    if new_pass_user != repetir_pass_user:
                        return 2
                    else:
                        try:
                            nueva_password = generate_password_hash(new_pass_user)
                            conexion_upd = _LoginDatabase.obtener_conexion_seguridad()
                            cursor_upd = conexion_upd.cursor()
                            try:
                                querySQL = """
                                    UPDATE usuarios
                                    SET 
                                        nombre = %s,
                                        contrasena = %s
                                    WHERE id_usuarios = %s
                                """
                                params = (name_surname, nueva_password, id_user)
                                cursor_upd.execute(querySQL, params)
                                conexion_upd.commit()
                                return cursor_upd.rowcount or []
                            finally:
                                cursor_upd.close()
                                conexion_upd.close()
                        except Exception as e:
                            print(f"Ocurrió en procesar_update_perfil: {e}")
                            return []
        else:
            return 0
    finally:
        cursor.close()
        conexion_MySQLdb.close()


def updatePefilSinPass(id_user, name_surname):
    try:
        conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion_MySQLdb.cursor()
        try:
            querySQL = """
                UPDATE usuarios
                SET 
                    nombre = %s
                WHERE id_usuarios = %s
            """
            params = (name_surname, id_user)
            cursor.execute(querySQL, params)
            conexion_MySQLdb.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion_MySQLdb.close()
    except Exception as e:
        print(f"Ocurrió un error en la funcion updatePefilSinPass: {e}")
        return []


def dataLoginSesion():
    try:
        conexion_MySQLdb = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion_MySQLdb.cursor(dictionary=True)
        try:
            querySQL = "SELECT nombre, correo, rol FROM usuarios WHERE id_usuarios = %s"
            cursor.execute(querySQL, (session['id'],))
            info_perfil = cursor.fetchone()
            if not info_perfil:
                return {}
            return {
                "id": session['id'],
                "name_surname": session['name_surname'],
                "email_user": session['email_user'],
                "rol": info_perfil.get('rol', 'Usuario')
            }
        finally:
            cursor.close()
            conexion_MySQLdb.close()
    except Exception as e:
        print(f"Error en info_perfil_session : {e}")
        return {}


# ============================================
# ACTUALIZACIÓN DE PERFIL VÍA AJAX (Tipo Instagram)
# Sin contraseña actual obligatoria
# ============================================
def procesar_imagen_avatar(foto):
    """Guarda la imagen de avatar y retorna la ruta relativa para la BD."""
    extensiones_permitidas = ('.png', '.jpg', '.jpeg', '.gif', '.webp')
    filename = secure_filename(foto.filename)
    extension = os.path.splitext(filename)[1].lower()
    if extension not in extensiones_permitidas:
        raise ValueError('Formato de imagen no permitido (use PNG, JPG, JPEG, GIF o WEBP).')

    nombre_file = (uuid.uuid4().hex)[:40] + extension
    basepath = os.path.abspath(os.path.dirname(__file__))
    upload_dir = os.path.join(basepath, '../static/assets/img/avatars/')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir, mode=0o750)

    foto.save(os.path.join(upload_dir, nombre_file))
    return 'assets/img/avatars/' + nombre_file


def procesar_update_perfil_ajax(request):
    """Actualiza nombre, correo y/o avatar del usuario conectado (sin clave actual)."""
    id_user = session['id']
    name_surname = (request.form.get('name_surname') or '').strip()
    email_user = (request.form.get('email_user') or '').strip()
    avatar_file = request.files.get('profile_img') if 'profile_img' in request.files else None

    cambios = {}

    if name_surname:
        if len(name_surname) < 3:
            raise ValueError('El nombre debe tener al menos 3 caracteres.')
        cambios['nombre'] = name_surname

    if email_user:
        if not re.match(EMAIL_REGEX, email_user):
            raise ValueError('El formato del correo electrónico no es válido.')
        conexion = _LoginDatabase.obtener_conexion_seguridad()
        cursor = conexion.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id_usuarios FROM usuarios WHERE correo = %s AND id_usuarios != %s",
                (email_user, id_user)
            )
            if cursor.fetchone():
                raise ValueError('El correo ya está registrado por otro usuario.')
        finally:
            cursor.close()
            conexion.close()
        cambios['correo'] = email_user

    if avatar_file and avatar_file.filename:
        cambios['avatar'] = procesar_imagen_avatar(avatar_file)

    if not cambios:
        raise ValueError('No se enviaron cambios válidos.')

    # Validate that all fields are allowed columns
    for campo in cambios:
        if campo not in _PROFILE_COLUMNS:
            raise ValueError(f'Campo no permitido: {campo}')

    conexion = _LoginDatabase.obtener_conexion_seguridad()
    cursor = conexion.cursor()
    try:
        campos_sql = ', '.join(
            f"{_PROFILE_COLUMNS[campo]} = %s" for campo in cambios
        )
        sql = "UPDATE usuarios SET " + campos_sql + " WHERE id_usuarios = %s"
        params = list(cambios.values()) + [id_user]
        cursor.execute(sql, params)
        conexion.commit()
        if cursor.rowcount == 0:
            raise ValueError('No se pudo actualizar el perfil.')
    finally:
        cursor.close()
        conexion.close()

    if 'nombre' in cambios:
        session['name_surname'] = cambios['nombre']
    if 'correo' in cambios:
        session['email_user'] = cambios['correo']

    return {
        'success': True,
        'message': 'Cambios guardados correctamente.',
        'avatar': cambios.get('avatar')
    }


def procesar_update_clave_ajax(request):
    """Cambia la contraseña del usuario conectado sin pedir la clave actual."""
    id_user = session['id']
    new_pass_user = (request.form.get('new_pass_user') or '').strip()
    repetir_pass_user = (request.form.get('repetir_pass_user') or '').strip()

    if not new_pass_user or not repetir_pass_user:
        raise ValueError('Debes completar ambos campos de contraseña.')
    if new_pass_user != repetir_pass_user:
        raise ValueError('Las contraseñas no coinciden.')
    if not re.match(PASSWORD_REGEX, new_pass_user):
        raise ValueError('La contraseña debe tener entre 8-12 caracteres, incluir letras y al menos un símbolo especial.')

    conexion = _LoginDatabase.obtener_conexion_seguridad()
    cursor = conexion.cursor()
    try:
        nueva_password = generate_password_hash(new_pass_user)
        cursor.execute(
            "UPDATE usuarios SET contrasena = %s WHERE id_usuarios = %s",
            (nueva_password, id_user)
        )
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

    return {'success': True, 'message': 'Contraseña actualizada correctamente.'}
