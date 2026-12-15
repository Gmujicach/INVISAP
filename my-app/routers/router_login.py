from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from conexion.conexionBD import ConexionBD
from werkzeug.security import check_password_hash, generate_password_hash
from controllers.funciones_login import *
from controllers.strategies import AuthContext, DatabaseLoginStrategy
from services.bitacora_service import BitacoraService
from models.model_seguridad import RolPermisoModel
from app import get_limiter
import logging
import re
from controllers.funciones_solicitud import obtener_dashboard_datos

# Importar el servicio de email
from flask import current_app
from services.email_service import EmailService

_logger = logging.getLogger('invisap.login')

login_bp = Blueprint('login_bp', __name__)
PATH_URL_LOGIN = "login"


class _LoginRouterDatabase(ConexionBD):
    """Acceso heredado a la base de datos para este módulo."""


# Contexto de autenticación inyectado con la estrategia de base de datos
auth_context = AuthContext(DatabaseLoginStrategy())

# Regex para validación de contraseña (Prof. Escalona)
PASSWORD_REGEX = r'^(?=.*[A-Za-zÁÉÍÓÚáéíóúÑñ])(?=.*[^A-Za-z0-9ÁÉÍÓÚáéíóúÑñ]).{8,12}$'

@login_bp.route('/sobre-nosotros', methods=['GET'])
def sobre_nosotros():
    return render_template('sobre_nosotros.html')


@login_bp.route('/', methods=['GET'])
def inicio():
    if 'conectado' in session:
        from controllers.UserController import verificar_permiso

        if verificar_permiso('reportes') and verificar_permiso('solicitudes'):
            stats = obtener_dashboard_datos()
            puede_ver_prioridad = verificar_permiso('prioridad')
            solicitudes_priorizadas = (
                stats.get('pendientes_priorizadas', []) if puede_ver_prioridad else []
            )
            return render_template(
                'home/dashboard.html',
                dataLogin=dataLoginSesion(),
                stats=stats,
                solicitudes_priorizadas=solicitudes_priorizadas,
                puede_ver_prioridad=puede_ver_prioridad,
            )

        destinos_modulos = (
            ('solicitudes', 'lista_solicitudes'),
            ('proyectos', 'home_bp.viewFormProyectos'),
            ('obras', 'obra_bp.vista_gestionar_obras'),
            ('publicaciones', 'home_bp.lista_publicaciones'),
            ('contrataciones', 'contrataciones_bp.gestionar_contrataciones'),
            ('empresas', 'lista_empresas'),
            ('empleados', 'empleado_bp.list_empleados'),
            ('inspecciones', 'inspeccion_bp.list_inspecciones'),
            ('evidencias', 'evidencia_bp.show_listar_evidencias'),
            ('informes', 'home_bp.viewFormInforme_avan_obras'),
            ('reportes', 'home_bp.viewFormReportesEstadisticos'),
            ('gravedad', 'home_bp.viewFormGravedad'),
            ('prioridad', 'home_bp.viewFormPrioridad'),
            ('maquinaria', 'home_bp.viewFormMaquinaria'),
            ('usuarios', 'user_bp.list_users'),
            ('roles_permisos', 'home_bp.viewFormPermisos'),
            ('respaldos', 'home_bp.viewFormRespaldos'),
            ('bitacora', 'home_bp.viewBitacora'),
            ('manual', 'manual_sistema'),
        )
        for modulo, endpoint in destinos_modulos:
            if verificar_permiso(modulo):
                return redirect(url_for(endpoint))
        return 'Tu cuenta no tiene módulos autorizados. Contacta al administrador.', 403
    else:
        return render_template('landing.html')


@login_bp.route('/mi-perfil', methods=['GET'])
def perfil():
    if 'conectado' in session:
        return render_template(f'perfil/perfil.html', info_perfil_session=info_perfil_session())
    else:
        return redirect(url_for('login_bp.inicio'))


@login_bp.route('/register-user', methods=['GET'])
def cpanelRegisterUser():
    if 'conectado' in session:
        return redirect(url_for('login_bp.inicio'))
    else:
        return render_template(f'{PATH_URL_LOGIN}/auth_register.html')


@login_bp.route('/recovery-password', methods=['GET'])
def cpanelRecoveryPassUser():
    if 'conectado' in session:
        return redirect(url_for('login_bp.inicio'))
    else:
        return render_template(f'{PATH_URL_LOGIN}/auth_forgot_password.html')


@login_bp.route('/saved-register', methods=['POST'])
def cpanelResgisterUserBD():
    if request.method == 'POST' and 'nombre' in request.form and 'pass_user' in request.form:
        nombre = request.form['nombre']
        correo = request.form['correo']
        cedula = request.form['cedula_usuario']
        pass_user = request.form['pass_user']
        rol = 'Usuario'

        resultData = recibeInsertRegisterUser(nombre, correo, pass_user, cedula, rol)
        if (resultData != 0):
            flash('La cuenta fue creada correctamente.', 'success')
            return redirect(url_for('login_bp.inicio'))
        else:
            flash('No se pudo crear la cuenta. Verifica los datos e inténtalo nuevamente.', 'danger')
            return redirect(url_for('login_bp.inicio'))
    else:
        flash('El método HTTP es incorrecto.', 'danger')
        return redirect(url_for('login_bp.inicio'))


@login_bp.route("/actualizar-datos-perfil", methods=['POST'])
def actualizarPerfil():
    if request.method == 'POST':
        if 'conectado' in session:
            respuesta = procesar_update_perfil(request.form)
            if respuesta == 1:
                flash('Los datos fueron actualizados correctamente.', 'success')
                return redirect(url_for('login_bp.inicio'))
            elif respuesta == 0:
                flash('La contraseña actual es incorrecta. Por favor, verifique.', 'danger')
                return redirect(url_for('login_bp.perfil'))
            elif respuesta == 2:
                flash('Las contraseñas no coinciden. Por favor, verifique.', 'danger')
                return redirect(url_for('login_bp.perfil'))
            elif respuesta == 3:
                flash('La Clave actual es obligatoria.', 'error')
                return redirect(url_for('login_bp.perfil'))
        else:
            flash('Primero debes iniciar sesión.', 'danger')
            return redirect(url_for('login_bp.inicio'))
    else:
        flash('Primero debes iniciar sesión.', 'danger')
        return redirect(url_for('login_bp.inicio'))


@login_bp.route('/actualizar-perfil-ajax', methods=['POST'])
def actualizarPerfilAjax():
    if 'conectado' not in session:
        return jsonify({'success': False, 'message': 'Debes iniciar sesión.'}), 401
    try:
        resultado = procesar_update_perfil_ajax(request)
        return jsonify(resultado)
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as e:
        print(f"Error en actualizarPerfilAjax: {e}")
        return jsonify({'success': False, 'message': 'Ocurrió un error al guardar los cambios.'}), 500


@login_bp.route('/actualizar-clave-perfil-ajax', methods=['POST'])
def actualizarClavePerfilAjax():
    if 'conectado' not in session:
        return jsonify({'success': False, 'message': 'Debes iniciar sesión.'}), 401
    try:
        resultado = procesar_update_clave_ajax(request)
        return jsonify(resultado)
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as e:
        print(f"Error en actualizarClavePerfilAjax: {e}")
        return jsonify({'success': False, 'message': 'Ocurrió un error al cambiar la contraseña.'}), 500


@login_bp.route('/login', methods=['GET', 'POST'])
def loginCliente():
    if 'conectado' in session:
        return redirect(url_for('login_bp.inicio'))
    else:
        if request.method == 'POST' and 'nombre' in request.form and 'pass_user' in request.form:
            nombre_usuario = str(request.form['nombre'])
            pass_user = str(request.form['pass_user'])

            # Verificar reCAPTCHA (protección contra bots / fuerza bruta)
            token_recaptcha = request.form.get('g-recaptcha-response')
            valido, mensaje_recaptcha = verificar_recaptcha(token_recaptcha)
            if not valido:
                flash(mensaje_recaptcha, 'danger')
                return render_template(f'{PATH_URL_LOGIN}/base_login.html')

            result = auth_context.login(nombre_usuario, pass_user)

            if result['status'] == 'ok':
                account = result['account']
                session['conectado'] = True
                session['id'] = account['id_usuarios']
                session['name_surname'] = account['nombre']
                session['email_user'] = account['correo']
                session['rol'] = account.get('rol', 'Usuario')
                # Activar expiración de sesión configurada en app.config
                session.permanent = True

                # Cachear permisos y perfil en sesión para evitar queries en cada request
                try:
                    permisos = RolPermisoModel().obtener_nombres_modulos_por_rol(session['rol'])
                    session['permisos_cache'] = list(permisos) if permisos else []
                except Exception as e:
                    _logger.warning('Error cacheando permisos: %s', e)
                    session['permisos_cache'] = []

                try:
                    perfil_data = info_perfil_session()
                    if perfil_data:
                        session['perfil_cache'] = perfil_data[0]
                except Exception as e:
                    _logger.warning('Error cacheando perfil: %s', e)
                    session['perfil_cache'] = {}

                flash('¡Inicio de sesión exitoso!', 'success')

                BitacoraService.registrar_accion(
                    session=session,
                    accion='LOGIN',
                    modulo='Login',
                    descripcion=f'Usuario {account["nombre"]} inició sesión.'
                )

                return redirect(url_for('login_bp.inicio'))
            elif result['status'] == 'inactivo':
                flash('Tu usuario se encuentra inactivo. Contacta al administrador para reactivarlo.', 'danger')
                return render_template(f'{PATH_URL_LOGIN}/base_login.html')
            else:
                flash('Credenciales incorrectas o usuario inactivo.', 'danger')
                return render_template(f'{PATH_URL_LOGIN}/base_login.html')
        else:
            if request.method == 'POST':
                flash('Primero debes iniciar sesión.', 'danger')
            return render_template(f'{PATH_URL_LOGIN}/base_login.html')


# ============================================
# NUEVAS RUTAS PARA RECUPERACIÓN DE CONTRASEÑA
# ============================================

@login_bp.route('/enviar-otp', methods=['POST'])
def enviarOTP():
    """
    Ruta para enviar el código OTP al correo del usuario
    Validaciones con Regex según Prof. Escalona
    """
    if request.method == 'POST':
        correo = request.form.get('email_user', '').strip()
        
        # Validación de formato de email con Regex
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, correo):
            flash('El formato del correo electrónico no es válido.', 'error')
            return redirect(url_for('login_bp.cpanelRecoveryPassUser'))
        
        # Verificar que el usuario existe y está activo
        try:
            conexion = _LoginRouterDatabase.obtener_conexion_seguridad()
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(
                "SELECT nombre, correo FROM usuarios WHERE correo = %s AND estado = 1", 
                [correo]
            )
            user = cursor.fetchone()
            cursor.close()
            conexion.close()
            
            if user:
                # Enviar OTP
                success, otp_code, message = get_email_service().send_otp_email(
                    correo, 
                    user['nombre']
                )
                
                if success:
                    # Guardar el correo y el código en sesión temporal para la verificación
                    session['recovery_email'] = correo
                    session['otp_code_temp'] = otp_code  # Guardar el código para mostrar en pantalla
                    flash(message, 'success')
                    if 'modo prueba' in message:
                        flash(f'Tu código de verificación es: {otp_code}. Guárdalo para ingresarlo.', 'info')
                    return redirect(url_for('login_bp.verificarOTP'))
                else:
                    flash(f'Error al enviar el código: {message}', 'danger')
                    return redirect(url_for('login_bp.cpanelRecoveryPassUser'))
            else:
                # Por seguridad, no revelar si el correo existe o no
                flash('Si el correo está registrado, recibirás un código de verificación.', 'info')
                return redirect(url_for('login_bp.cpanelRecoveryPassUser'))
                
        except Exception as e:
            print(f"Error en enviarOTP: {e}")
            flash('Ocurrió un error al procesar tu solicitud.', 'danger')
            return redirect(url_for('login_bp.cpanelRecoveryPassUser'))
    
    return redirect(url_for('login_bp.cpanelRecoveryPassUser'))


@login_bp.route('/verificar-otp', methods=['GET', 'POST'])
def verificarOTP():
    """
    Ruta para verificar el código OTP ingresado por el usuario
    """
    # Verificar que hay una sesión de recuperación activa
    if 'recovery_email' not in session:
        flash('Sesión de recuperación expirada. Inicia el proceso nuevamente.', 'warning')
        return redirect(url_for('login_bp.cpanelRecoveryPassUser'))
    
    if request.method == 'POST':
        otp_ingresado = request.form.get('otp_code', '').strip()
        correo = session.get('recovery_email')
        
        # Validar formato del OTP (4 dígitos)
        if not re.match(r'^\d{4}$', otp_ingresado):
            flash('El código debe contener exactamente 4 dígitos.', 'error')
            return render_template(f'{PATH_URL_LOGIN}/auth_verify_otp.html')
        
        # Verificar OTP
        valid, message = get_email_service().verify_otp(correo, otp_ingresado)
        
        if valid:
            # OTP válido - permitir cambio de contraseña
            session['otp_verified'] = True
            session.pop('otp_code_temp', None)  # Limpiar código temporal
            flash('Código verificado correctamente. Ahora puedes cambiar tu contraseña.', 'success')
            return redirect(url_for('login_bp.restablecerClave'))
        else:
            flash(message, 'danger')
            return render_template(f'{PATH_URL_LOGIN}/auth_verify_otp.html')
    
    return render_template(f'{PATH_URL_LOGIN}/auth_verify_otp.html')


@login_bp.route('/restablecer-clave', methods=['GET', 'POST'])
def restablecerClave():
    """
    Ruta para restablecer la contraseña después de verificar el OTP
    """
    # Verificar que el OTP fue verificado
    if 'otp_verified' not in session or not session.get('otp_verified'):
        flash('Debes verificar el código OTP primero.', 'warning')
        return redirect(url_for('login_bp.verificarOTP'))
    
    if request.method == 'POST':
        nueva_clave = request.form.get('new_password', '').strip()
        confirmar_clave = request.form.get('confirm_password', '').strip()
        correo = session.get('recovery_email')
        
        # Validaciones según Prof. Escalona
        if not nueva_clave or not confirmar_clave:
            flash('Todos los campos son obligatorios.', 'error')
            return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')
        
        if nueva_clave != confirmar_clave:
            flash('Las contraseñas no coinciden.', 'error')
            return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')
        
        # Validar formato de contraseña con Regex
        if not re.match(PASSWORD_REGEX, nueva_clave):
            flash('La contraseña debe tener entre 8-12 caracteres, incluir letras y al menos un símbolo especial.', 'error')
            return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')
        
        # Actualizar contraseña en la base de datos
        try:
            conexion = _LoginRouterDatabase.obtener_conexion_seguridad()
            cursor = conexion.cursor()
            
            nueva_password_hash = generate_password_hash(nueva_clave)
            
            sql = """
                UPDATE usuarios 
                SET contrasena = %s,
                    otp_code = NULL,
                    otp_expiry = NULL,
                    otp_attempts = 0
                WHERE correo = %s AND estado = 1
            """
            cursor.execute(sql, (nueva_password_hash, correo))
            conexion.commit()
            
            if cursor.rowcount > 0:
                # Limpiar sesión de recuperación
                session.pop('recovery_email', None)
                session.pop('otp_verified', None)
                
                flash('¡Contraseña restablecida exitosamente! Ya puedes iniciar sesión.', 'success')
                return redirect(url_for('login_bp.inicio'))
            else:
                flash('Error al actualizar la contraseña.', 'danger')
                return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')
                
        except Exception as e:
            print(f"Error al restablecer contraseña: {e}")
            flash('Ocurrió un error al actualizar la contraseña.', 'danger')
            return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()
    
    return render_template(f'{PATH_URL_LOGIN}/auth_reset_password.html')


@login_bp.route('/closed-session', methods=['GET'])
def logout():
    if request.method == 'GET':
        if 'conectado' in session:
            # Guardar info para bitácora antes de limpiar
            nombre_usuario = session.get('name_surname', 'Usuario')
            
            session.pop('conectado', None)
            session.pop('id', None)
            session.pop('name_surname', None)
            session.pop('email_user', None)
            session.pop('rol', None)
            session.pop('permisos_cache', None)
            session.pop('perfil_cache', None)
            session.pop('recovery_email', None)
            session.pop('otp_verified', None)
            session.pop('otp_code_temp', None)

            BitacoraService.registrar_accion(
                session={'name_surname': nombre_usuario},
                accion='LOGOUT',
                modulo='Login',
                descripcion=f'Usuario {nombre_usuario} cerró la sesión.'
            )
            flash('Tu sesión fue cerrada correctamente.', 'success')
            return redirect(url_for('login_bp.inicio'))
        else:
            flash('Recuerde que debe iniciar sesión.', 'danger')
            return render_template(f'{PATH_URL_LOGIN}/base_login.html')
