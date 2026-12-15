"""
UsuarioModel — Modelo SOLID/POO para gestión de usuarios del sistema.
Implementa encapsulamiento, validaciones Regex, hash de contraseñas, borrado lógico y herencia de BaseModel.
"""

import re
from werkzeug.security import generate_password_hash, check_password_hash
from models.base_model import BaseModel
from services.cedula_service import normalizar_cedula

DEFAULT_AVATAR = 'assets/img/avatars/1.png'

_ROLES_VALIDOS = {'Super Usuario', 'Administrador', 'Admin', 'Gerente', 'Inspector', 'Usuario', 'Comunidad'}


class UsuarioModel(BaseModel):
    """Repositorio de usuarios con validación, encapsulamiento y seguridad."""

    _RE_NOMBRE = re.compile(r'^[\w\s\.\-áéíóúÁÉÍÓÚñÑ]{3,50}$', re.UNICODE)
    _RE_CORREO = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    _RE_AVATAR = re.compile(r'^[\w\/\.\-]{1,100}$')

    def __init__(self, id_usuarios=None, nombre=None, correo=None, contrasena=None,
                 cedula=None, rol='Usuario', avatar=None):
        # --- Atributos PRIVADOS para encapsulamiento (POO) ---
        self.__id_usuarios = id_usuarios
        self.__nombre = nombre
        self.__correo = correo
        self.__contrasena = contrasena
        self.__cedula = cedula
        self.__rol = rol
        self.__avatar = avatar
        self.__asegurar_tabla_usuarios()

    # ========== GETTERS Y SETTERS (Encapsulamiento) ==========

    def get_id(self):
        return self.__id_usuarios

    def set_id(self, valor):
        if valor is not None and (not isinstance(valor, int) or valor <= 0):
            raise ValueError("ID de usuario debe ser un entero positivo.")
        self.__id_usuarios = valor

    def get_nombre(self):
        return self.__nombre

    def set_nombre(self, valor):
        if not self._validar_nombre(valor):
            raise ValueError("Nombre inválido. Mínimo 3, máximo 50 caracteres (letras, números, espacios y .-_).")
        self.__nombre = str(valor).strip()

    def get_correo(self):
        return self.__correo

    def set_correo(self, valor):
        if valor and not self._validar_correo(valor):
            raise ValueError("Correo electrónico inválido.")
        self.__correo = str(valor).strip().lower() if valor else None

    def get_cedula(self):
        return self.__cedula

    def set_cedula(self, valor):
        self.__cedula = normalizar_cedula(valor)

    def get_rol(self):
        return self.__rol

    def set_rol(self, valor):
        if valor is not None and valor not in _ROLES_VALIDOS:
            raise ValueError(f"Rol inválido. Valores permitidos: {', '.join(sorted(_ROLES_VALIDOS))}")
        self.__rol = valor

    def get_avatar(self):
        return self.__avatar or DEFAULT_AVATAR

    def set_avatar(self, valor):
        if valor and not self._RE_AVATAR.match(str(valor)):
            raise ValueError("Ruta de avatar inválida.")
        self.__avatar = str(valor).strip() if valor else DEFAULT_AVATAR

    def get_contrasena(self):
        return self.__contrasena

    def set_contrasena(self, valor):
        self.__contrasena = valor if valor else None

    def verificar_contrasena(self, contrasena_plana):
        """Verifica una contraseña en texto plano contra el hash almacenado."""
        if not self.__contrasena:
            return False
        return check_password_hash(self.__contrasena, contrasena_plana)

    # ========== MÉTODOS PRIVADOS DE VALIDACIÓN ==========

    def _validar_nombre(self, valor):
        return bool(self._RE_NOMBRE.match(str(valor or '').strip()))

    def _validar_correo(self, valor):
        return bool(self._RE_CORREO.match(str(valor or '').strip()))

    def _validar_cedula(self, valor):
        try:
            normalizar_cedula(valor)
            return True
        except ValueError:
            return False

    def _validar_para_registro(self):
        if not self._validar_nombre(self.__nombre):
            raise ValueError("Nombre inválido.")
        if not self._validar_correo(self.__correo):
            raise ValueError("Correo inválido.")
        if not self._validar_cedula(self.__cedula):
            raise ValueError("Cédula inválida. Debe tener 7 u 8 dígitos.")
        if not self.__contrasena:
            raise ValueError("La contraseña es obligatoria para nuevos usuarios.")
        if self.__rol not in _ROLES_VALIDOS:
            raise ValueError("Rol inválido.")

    def _validar_para_actualizacion(self):
        if not self._validar_nombre(self.__nombre):
            raise ValueError("Nombre inválido.")
        if not self._validar_correo(self.__correo):
            raise ValueError("Correo inválido.")
        if not self._validar_cedula(self.__cedula):
            raise ValueError("Cédula inválida. Debe tener 7 u 8 dígitos.")
        if self.__rol not in _ROLES_VALIDOS:
            raise ValueError("Rol inválido.")

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __asegurar_tabla_usuarios(self):
        try:
            conexion = self.obtener_conexion_seguridad()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("SHOW COLUMNS FROM usuarios LIKE 'estado'")
                if not cursor.fetchone():
                    cursor.execute("ALTER TABLE usuarios ADD COLUMN estado TINYINT NOT NULL DEFAULT 1")
                    conexion.commit()
                cursor.close()
                conexion.close()
        except Exception as e:
            print(f"[DB] No se pudo asegurar tabla usuarios: {e}")

    def __ejecutar_consulta(self, sql, valores=None, un_solo_registro=False, dictionary=True):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return None if un_solo_registro else []
            cursor = conexion.cursor(dictionary=dictionary)
            if valores:
                cursor.execute(sql, valores)
            else:
                cursor.execute(sql)
            return cursor.fetchone() if un_solo_registro else cursor.fetchall()
        except Exception as e:
            print(f"[UsuarioModel] Error en consulta: {e}")
            return None if un_solo_registro else []
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __ejecutar_modificacion(self, sql, valores, retornar_rowcount=False, retornar_lastrowid=False):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return 0 if retornar_rowcount else (None if retornar_lastrowid else False)
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            if retornar_rowcount:
                return cursor.rowcount > 0
            if retornar_lastrowid:
                return cursor.lastrowid
            return True
        except Exception as e:
            print(f"[UsuarioModel] Error en modificación: {e}")
            if conexion:
                conexion.rollback()
            return 0 if retornar_rowcount else (None if retornar_lastrowid else False)
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __buscar_por_nombre_db(self, nombre):
        sql = "SELECT * FROM usuarios WHERE nombre = %s"
        return self.__ejecutar_consulta(sql, (nombre,), un_solo_registro=True)

    def __buscar_por_email_db(self, email):
        sql = "SELECT * FROM usuarios WHERE correo = %s"
        return self.__ejecutar_consulta(sql, (email,), un_solo_registro=True)

    def __validar_duplicados_db(self, correo, cedula):
        sql = "SELECT id_usuarios FROM usuarios WHERE correo = %s OR cedula_usuario = %s"
        return self.__ejecutar_consulta(sql, (correo, cedula), un_solo_registro=True) is not None

    def __listar_todos_db(self):
        sql = "SELECT id_usuarios, nombre, correo, cedula_usuario, rol, avatar, estado FROM usuarios"
        usuarios = self.__ejecutar_consulta(sql)
        if usuarios:
            for user in usuarios:
                if not user.get('avatar'):
                    user['avatar'] = DEFAULT_AVATAR
        return usuarios or []

    def __buscar_por_id_db(self, id_usuario, con_contrasena=False):
        campos = "id_usuarios, nombre, correo, cedula_usuario, rol, avatar, estado"
        if con_contrasena:
            campos += ", contrasena"
        sql = f"SELECT {campos} FROM usuarios WHERE id_usuarios = %s"
        user = self.__ejecutar_consulta(sql, (id_usuario,), un_solo_registro=True)
        if user and not user.get('avatar'):
            user['avatar'] = DEFAULT_AVATAR
        return user

    def __registrar_db(self):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return False
            self._validar_para_registro()
            sql = "INSERT INTO usuarios (nombre, correo, contrasena, cedula_usuario, rol) VALUES (%s, %s, %s, %s, %s)"
            valores = (self.__nombre, self.__correo, self.__contrasena, self.__cedula, self.__rol)
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            nuevo_id = cursor.lastrowid
            if nuevo_id:
                self.__id_usuarios = nuevo_id
            return True
        except ValueError:
            raise
        except Exception as e:
            print(f"[UsuarioModel] Error registrando: {e}")
            if conexion:
                conexion.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __actualizar_db(self):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return False
            self._validar_para_actualizacion()
            if self.__contrasena:
                sql = "UPDATE usuarios SET nombre=%s, correo=%s, cedula_usuario=%s, rol=%s, contrasena=%s WHERE id_usuarios=%s"
                valores = (self.__nombre, self.__correo, self.__cedula, self.__rol, self.__contrasena, self.__id_usuarios)
            else:
                sql = "UPDATE usuarios SET nombre=%s, correo=%s, cedula_usuario=%s, rol=%s WHERE id_usuarios=%s"
                valores = (self.__nombre, self.__correo, self.__cedula, self.__rol, self.__id_usuarios)
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            return cursor.rowcount > 0
        except ValueError:
            raise
        except Exception as e:
            print(f"[UsuarioModel] Error actualizando: {e}")
            if conexion:
                conexion.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __eliminar_logico_db(self):
        sql = "UPDATE usuarios SET estado = 0 WHERE id_usuarios = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_usuarios,), retornar_rowcount=True)

    def __eliminar_fisico_db(self):
        sql = "DELETE FROM usuarios WHERE id_usuarios = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_usuarios,))

    def __existe_y_activo_db(self, id_usuario):
        sql = "SELECT id_usuarios FROM usuarios WHERE id_usuarios = %s"
        return self.__ejecutar_consulta(sql, (id_usuario,), un_solo_registro=True) is not None

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def buscar_por_nombre(self, nombre):
        """Método público para buscar usuario por nombre."""
        return self.__buscar_por_nombre_db(nombre)

    def buscar_por_email(self, email):
        """Método público para buscar usuario por email."""
        return self.__buscar_por_email_db(email)

    def validar_duplicados(self, correo, cedula):
        """Método público para validar duplicados de correo o cédula."""
        return self.__validar_duplicados_db(correo, cedula)

    def listar_todos(self):
        """Método público para listar todos los usuarios."""
        return self.__listar_todos_db()

    def buscar_por_id(self, id_usuario):
        """Método público para buscar usuario por ID (sin contraseña)."""
        return self.__buscar_por_id_db(id_usuario, con_contrasena=False)

    def buscar_por_id_con_contrasena(self, id_usuario):
        """Método público para buscar usuario por ID (con contraseña para login)."""
        return self.__buscar_por_id_db(id_usuario, con_contrasena=True)

    def incluir(self, data):
        """Método público para registrar un nuevo usuario."""
        self.set_nombre(data.get('nombre'))
        self.set_correo(data.get('correo'))
        self.set_cedula(data.get('cedula_usuario'))
        self.set_rol(data.get('rol', 'Usuario'))
        pass_user = data.get('pass_user')
        if pass_user:
            self.set_contrasena(generate_password_hash(pass_user))
        return self.__registrar_db()

    def actualizar(self, id_user, name, email, cedula, rol, password=None):
        """Método público para actualizar un usuario."""
        self.set_id(id_user)
        self.set_nombre(name)
        self.set_correo(email)
        self.set_cedula(cedula)
        self.set_rol(rol)
        if password:
            self.set_contrasena(generate_password_hash(password))
        else:
            self.set_contrasena(None)
        return self.__actualizar_db()

    def guardar(self):
        """Método público para guardar (insertar o actualizar según ID)."""
        if self.__id_usuarios:
            return self.__actualizar_db()
        return self.__registrar_db()

    def eliminar(self, id_usuario=None):
        """Método público para eliminar físicamente un usuario por ID."""
        if id_usuario:
            self.set_id(id_usuario)
        if self.__id_usuarios:
            return self.__eliminar_fisico_db()
        return False

    def existe_y_activo(self, id_usuario):
        """Método público para verificar si un usuario existe y está activo."""
        return self.__existe_y_activo_db(id_usuario)