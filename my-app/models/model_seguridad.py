"""
model_seguridad.py — Modelos POO para la gestión dinámica de
Roles, Módulos y Permisos en la base de datos `invilara_seguridad`.

Tablas: modulos, roles, roles_permisos, usuarios_permisos.
Patrón: Encapsulamiento estricto + herencia de BaseModel → ConexionBD.
Conexión: self.obtener_conexion_seguridad() heredada de BaseModel.
"""

import re
from models.base_model import BaseModel
from conexion.conexionBD import connectionBD_invilara_seguridad


class ModuloModel(BaseModel):
    """Catálogo de módulos del sistema (sidebar)."""

    _RE_NOMBRE = re.compile(r'^[a-z0-9_]{2,40}$')
    _RE_TEXTO = re.compile(r'^[\w\s\.\,\-\#áéíóúÁÉÍÓÚñÑ\/]{0,255}$', re.UNICODE)
    _TIPOS_VALIDOS = {'CRUD', 'Transaccional', 'Enlace'}

    def __init__(self, nombre=None, descripcion=None, url=None,
                 tipo='CRUD', icono=None, orden=0, estado=1, id_modulo=None):
        # --- Atributos PRIVADOS para encapsulamiento (POO) ---
        self.__id_modulo = id_modulo
        self.__nombre = nombre
        self.__descripcion = descripcion
        self.__url = url
        self.__tipo = tipo
        self.__icono = icono
        self.__orden = orden
        self.__estado = estado
        self.__asegurar_tabla_modulos()

    # ========== GETTERS Y SETTERS (Encapsulamiento) ==========

    def get_id_modulo(self):
        return self.__id_modulo

    def set_id_modulo(self, valor):
        if valor is not None and (not isinstance(valor, int) or valor <= 0):
            raise ValueError("ID de módulo debe ser un entero positivo.")
        self.__id_modulo = valor

    def get_nombre(self):
        return self.__nombre

    def set_nombre(self, valor):
        if not self._validar_nombre(valor):
            raise ValueError("El nombre (clave) del módulo es inválido. Use minúsculas, números y guion bajo (2-40).")
        self.__nombre = str(valor).strip()

    def get_descripcion(self):
        return self.__descripcion

    def set_descripcion(self, valor):
        if valor and not self._RE_TEXTO.match(str(valor).strip()):
            raise ValueError("La descripción contiene caracteres no permitidos.")
        self.__descripcion = self._limpiar_texto(valor or '', 255)

    def get_url(self):
        return self.__url

    def set_url(self, valor):
        if not valor or not str(valor).strip().startswith('/'):
            raise ValueError("La URL del módulo es obligatoria y debe iniciar con '/'.")
        self.__url = str(valor).strip()

    def get_tipo(self):
        return self.__tipo

    def set_tipo(self, valor):
        if valor not in self._TIPOS_VALIDOS:
            raise ValueError("El tipo debe ser CRUD, Transaccional o Enlace.")
        self.__tipo = valor

    def get_icono(self):
        return self.__icono

    def set_icono(self, valor):
        self.__icono = str(valor).strip() if valor else None

    def get_orden(self):
        return self.__orden

    def set_orden(self, valor):
        try:
            self.__orden = int(valor) if valor is not None else 0
        except (TypeError, ValueError):
            self.__orden = 0

    def get_estado(self):
        return self.__estado

    def set_estado(self, valor):
        if valor not in (0, 1):
            raise ValueError("Estado debe ser 0 (inactivo) o 1 (activo).")
        self.__estado = valor

    # ========== MÉTODOS PRIVADOS DE VALIDACIÓN ==========

    def _validar_nombre(self, nombre):
        return bool(self._RE_NOMBRE.match(str(nombre or '').strip()))

    def _validar(self):
        if not self._validar_nombre(self.__nombre):
            raise ValueError("El nombre (clave) del módulo es inválido. Use minúsculas, números y guion bajo (2-40).")
        if not self.__url or not self.__url.strip().startswith('/'):
            raise ValueError("La URL del módulo es obligatoria y debe iniciar con '/'.")
        if self.__tipo not in self._TIPOS_VALIDOS:
            raise ValueError("El tipo debe ser CRUD, Transaccional o Enlace.")
        if self.__descripcion and not self._RE_TEXTO.match(self.__descripcion):
            raise ValueError("La descripción contiene caracteres no permitidos.")

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __asegurar_tabla_modulos(self):
        try:
            conexion = self.obtener_conexion_seguridad()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("SHOW COLUMNS FROM modulos LIKE 'estado'")
                if not cursor.fetchone():
                    cursor.execute("ALTER TABLE modulos ADD COLUMN estado TINYINT NOT NULL DEFAULT 1")
                    conexion.commit()
                cursor.close()
                conexion.close()
        except Exception as e:
            print(f"[DB] No se pudo asegurar tabla modulos: {e}")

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
            print(f"[ModuloModel] Error en consulta: {e}")
            return None if un_solo_registro else []
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __ejecutar_modificacion(self, sql, valores, retornar_rowcount=False,
                                retornar_lastrowid=False):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                if retornar_lastrowid:
                    return None
                return 0 if retornar_rowcount else False
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            if retornar_lastrowid:
                return cursor.lastrowid
            if retornar_rowcount:
                return cursor.rowcount > 0
            return True
        except Exception as e:
            print(f"[ModuloModel] Error en modificación: {e}")
            if retornar_lastrowid:
                return None
            return 0 if retornar_rowcount else False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __registrar_modulo_db(self):
        self._validar()
        sql = """INSERT INTO modulos (nombre, descripcion, url, tipo, icono, orden, estado)
                 VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        valores = (self.__nombre, self.__descripcion, self.__url,
                   self.__tipo, self.__icono, self.__orden, self.__estado)
        return self.__ejecutar_modificacion(sql, valores, retornar_lastrowid=True)

    def __actualizar_modulo_db(self):
        self._validar()
        sql = """UPDATE modulos
                 SET nombre = %s, descripcion = %s, url = %s, tipo = %s,
                     icono = %s, orden = %s, estado = %s
                 WHERE id_modulo = %s"""
        valores = (self.__nombre, self.__descripcion, self.__url,
                   self.__tipo, self.__icono, self.__orden,
                   self.__estado, self.__id_modulo)
        return self.__ejecutar_modificacion(sql, valores, retornar_rowcount=True)

    def __eliminar_modulo_db(self):
        sql = "UPDATE modulos SET estado = 0 WHERE id_modulo = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_modulo,), retornar_rowcount=True)

    def __consultar_activos_db(self):
        sql = ("SELECT id_modulo, nombre, descripcion, url, tipo, icono, orden, estado "
               "FROM modulos WHERE estado = 1 ORDER BY orden ASC, id_modulo ASC")
        return self.__ejecutar_consulta(sql)

    def __obtener_por_id_db(self, id_modulo):
        sql = ("SELECT id_modulo, nombre, descripcion, url, tipo, icono, orden, estado "
               "FROM modulos WHERE id_modulo = %s")
        return self.__ejecutar_consulta(sql, (id_modulo,), un_solo_registro=True)

    def __validar_nombre_existente_db(self, excluir_id=None):
        if excluir_id:
            sql = "SELECT 1 FROM modulos WHERE nombre = %s AND id_modulo <> %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, (self.__nombre, excluir_id), un_solo_registro=True) is not None
        else:
            sql = "SELECT 1 FROM modulos WHERE nombre = %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, (self.__nombre,), un_solo_registro=True) is not None

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def registrar(self):
        """Método público para registrar un módulo."""
        return self.__registrar_modulo_db()

    def consultar_activos(self):
        """Método público para consultar módulos activos."""
        return self.__consultar_activos_db()

    def obtener_por_id(self, id_modulo):
        """Método público para obtener módulo por ID."""
        return self.__obtener_por_id_db(id_modulo)

    def actualizar(self):
        """Método público para actualizar un módulo."""
        return self.__actualizar_modulo_db()

    def eliminar(self):
        """Método público para borrado lógico de un módulo."""
        return self.__eliminar_modulo_db()

    def validar_nombre_existente(self, excluir_id=None):
        """Método público para validar si el nombre ya existe."""
        return self.__validar_nombre_existente_db(excluir_id)


class RolModel(BaseModel):
    """Catálogo de roles/cargos."""

    _RE_NOMBRE = re.compile(r'^[A-Za-zÁÉÍÓÚáéíóúÑñ\s]{3,20}$')

    def __init__(self, nombre=None, descripcion=None, estado=1, id_rol=None):
        # --- Atributos PRIVADOS para encapsulamiento (POO) ---
        self.__id_rol = id_rol
        self.__nombre = str(nombre).strip() if nombre is not None else None
        self.__descripcion = descripcion
        self.__estado = estado
        self.__asegurar_tabla_roles()

    # ========== GETTERS Y SETTERS (Encapsulamiento) ==========

    def get_id_rol(self):
        return self.__id_rol

    def set_id_rol(self, valor):
        if valor is not None and (not isinstance(valor, int) or valor <= 0):
            raise ValueError("ID de rol debe ser un entero positivo.")
        self.__id_rol = valor

    def get_nombre(self):
        return self.__nombre

    def set_nombre(self, valor):
        if not self._validar_nombre(valor):
            raise ValueError("El nombre del rol es inválido (3-20 letras/espacios).")
        self.__nombre = str(valor).strip()

    def get_descripcion(self):
        return self.__descripcion

    def set_descripcion(self, valor):
        self.__descripcion = str(valor).strip() if valor else None

    def get_estado(self):
        return self.__estado

    def set_estado(self, valor):
        if valor not in (0, 1):
            raise ValueError("Estado debe ser 0 (inactivo) o 1 (activo).")
        self.__estado = valor

    # ========== MÉTODOS PRIVADOS DE VALIDACIÓN ==========

    def _validar_nombre(self, nombre):
        return bool(self._RE_NOMBRE.match(str(nombre or '').strip()))

    def _validar(self):
        if not self._validar_nombre(self.__nombre):
            raise ValueError("El nombre del rol es inválido (3-20 letras/espacios).")

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __asegurar_tabla_roles(self):
        try:
            conexion = self.obtener_conexion_seguridad()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("SHOW COLUMNS FROM roles LIKE 'estado'")
                if not cursor.fetchone():
                    cursor.execute("ALTER TABLE roles ADD COLUMN estado TINYINT NOT NULL DEFAULT 1")
                    conexion.commit()
                cursor.close()
                conexion.close()
        except Exception as e:
            print(f"[DB] No se pudo asegurar tabla roles: {e}")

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
            print(f"[RolModel] Error en consulta: {e}")
            return None if un_solo_registro else []
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __ejecutar_modificacion(self, sql, valores, retornar_rowcount=False,
                                retornar_lastrowid=False):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                if retornar_lastrowid:
                    return None
                return 0 if retornar_rowcount else False
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            if retornar_lastrowid:
                return cursor.lastrowid
            if retornar_rowcount:
                return cursor.rowcount > 0
            return True
        except Exception as e:
            print(f"[RolModel] Error en modificación: {e}")
            if retornar_lastrowid:
                return None
            return 0 if retornar_rowcount else False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __registrar_rol_db(self):
        self._validar()
        sql = "INSERT INTO roles (nombre, descripcion, estado) VALUES (%s, %s, %s)"
        valores = (self.__nombre, self.__descripcion, self.__estado)
        return self.__ejecutar_modificacion(sql, valores, retornar_lastrowid=True)

    def __actualizar_rol_db(self):
        self._validar()
        sql = "UPDATE roles SET nombre = %s, descripcion = %s, estado = %s WHERE id_rol = %s"
        valores = (self.__nombre, self.__descripcion, self.__estado, self.__id_rol)
        return self.__ejecutar_modificacion(sql, valores, retornar_rowcount=True)

    def __eliminar_rol_db(self):
        sql = "UPDATE roles SET estado = 0 WHERE id_rol = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_rol,), retornar_rowcount=True)

    def __consultar_activos_db(self):
        sql = "SELECT id_rol, nombre, descripcion, estado FROM roles WHERE estado = 1 ORDER BY id_rol ASC"
        return self.__ejecutar_consulta(sql)

    def __obtener_por_id_db(self, id_rol):
        sql = "SELECT id_rol, nombre, descripcion, estado FROM roles WHERE id_rol = %s"
        return self.__ejecutar_consulta(sql, (id_rol,), un_solo_registro=True)

    def __validar_nombre_existente_db(self, excluir_id=None):
        if excluir_id:
            sql = "SELECT 1 FROM roles WHERE nombre = %s AND id_rol <> %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, (self.__nombre, excluir_id), un_solo_registro=True) is not None
        else:
            sql = "SELECT 1 FROM roles WHERE nombre = %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, (self.__nombre,), un_solo_registro=True) is not None

    def __existe_super_usuario_activo_db(self, excluir_id=None):
        if excluir_id:
            sql = "SELECT id_rol FROM roles WHERE nombre = %s AND estado = 1 AND id_rol <> %s LIMIT 1"
            return self.__ejecutar_consulta(sql, ("Super Usuario", excluir_id), un_solo_registro=True) is not None
        else:
            sql = "SELECT id_rol FROM roles WHERE nombre = %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, ("Super Usuario",), un_solo_registro=True) is not None

    def __obtener_super_usuario_id_db(self):
        sql = "SELECT id_rol FROM roles WHERE nombre = %s AND estado = 1 LIMIT 1"
        row = self.__ejecutar_consulta(sql, ("Super Usuario",), un_solo_registro=True)
        return row['id_rol'] if row else None

    def __obtener_usuarios_por_rol_db(self):
        sql = """
            SELECT id_usuarios, nombre, correo, cedula_usuario, rol, avatar, estado
            FROM usuarios
            WHERE rol = %s AND estado = 1
            ORDER BY nombre ASC
        """
        return self.__ejecutar_consulta(sql, (self.__nombre,))

    def __validar_no_eliminar_super_usuario_db(self):
        sql = "SELECT nombre FROM roles WHERE id_rol = %s"
        row = self.__ejecutar_consulta(sql, (self.__id_rol,), un_solo_registro=True)
        return row and row.get('nombre', '').strip().lower() == 'super usuario'

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def registrar(self):
        """Método público para registrar un rol."""
        return self.__registrar_rol_db()

    def consultar_activos(self):
        """Método público para consultar roles activos."""
        return self.__consultar_activos_db()

    def obtener_por_id(self, id_rol):
        """Método público para obtener rol por ID."""
        return self.__obtener_por_id_db(id_rol)

    def actualizar(self):
        """Método público para actualizar un rol."""
        return self.__actualizar_rol_db()

    def eliminar(self):
        """Método público para borrado lógico de un rol (protege Super Usuario)."""
        if self.__validar_no_eliminar_super_usuario_db():
            return False
        return self.__eliminar_rol_db()

    def validar_nombre_existente(self, excluir_id=None):
        """Método público para validar si el nombre ya existe."""
        return self.__validar_nombre_existente_db(excluir_id)

    def existe_super_usuario_activo(self, excluir_id=None):
        """Método público para verificar si existe Super Usuario activo."""
        return self.__existe_super_usuario_activo_db(excluir_id)

    def obtener_super_usuario_id(self):
        """Método público para obtener ID del Super Usuario."""
        return self.__obtener_super_usuario_id_db()

    def obtener_usuarios_por_rol(self):
        """Método público para obtener usuarios por rol."""
        return self.__obtener_usuarios_por_rol_db()


class RolPermisoModel(BaseModel):
    """Asignación de permisos (CRUD granulares) de un rol sobre los módulos."""

    def __init__(self):
        # Este modelo no mantiene estado, solo provee operaciones de fachada
        pass

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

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
            print(f"[RolPermisoModel] Error en consulta: {e}")
            return None if un_solo_registro else []
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __ejecutar_modificacion(self, sql, valores, retornar_rowcount=False):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return 0 if retornar_rowcount else False
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            if retornar_rowcount:
                return cursor.rowcount > 0
            return True
        except Exception as e:
            print(f"[RolPermisoModel] Error en modificación: {e}")
            return 0 if retornar_rowcount else False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __obtener_por_rol_db(self, id_rol):
        sql = """
            SELECT m.id_modulo, m.nombre, m.url, m.tipo, m.icono,
                   COALESCE(rp.puede_ver, 0)      AS puede_ver,
                   COALESCE(rp.puede_crear, 0)    AS puede_crear,
                   COALESCE(rp.puede_editar, 0)   AS puede_editar,
                   COALESCE(rp.puede_eliminar, 0) AS puede_eliminar
            FROM modulos m
            LEFT JOIN roles_permisos rp
                   ON rp.id_modulo = m.id_modulo AND rp.id_rol = %s AND rp.estado = 1
            WHERE m.estado = 1
            ORDER BY m.orden ASC, m.id_modulo ASC
        """
        return self.__ejecutar_consulta(sql, (id_rol,))

    def __obtener_nombres_modulos_por_rol_db(self, nombre_rol):
        sql = """
            SELECT DISTINCT m.nombre
            FROM roles_permisos rp
            JOIN modulos m ON rp.id_modulo = m.id_modulo
            JOIN roles r ON rp.id_rol = r.id_rol
            WHERE r.nombre = %s
              AND rp.puede_ver = 1
              AND rp.estado = 1
              AND m.estado = 1
        """
        rows = self.__ejecutar_consulta(sql, (nombre_rol,))
        return [row['nombre'] for row in rows] if rows else []

    def __obtener_permiso_db(self, nombre_rol, id_usuario, nombre_modulo):
        sql = """
            SELECT rp.puede_ver, rp.puede_crear, rp.puede_editar, rp.puede_eliminar,
                   up.puede_ver AS usuario_puede_ver, up.puede_crear AS usuario_puede_crear,
                   up.puede_editar AS usuario_puede_editar, up.puede_eliminar AS usuario_puede_eliminar
            FROM modulos m
            LEFT JOIN roles r ON r.nombre = %s
            LEFT JOIN roles_permisos rp ON rp.id_rol = r.id_rol AND rp.id_modulo = m.id_modulo AND rp.estado = 1
            LEFT JOIN usuarios_permisos up ON up.id_usuario = %s AND up.id_modulo = m.id_modulo AND up.estado = 1
            WHERE m.nombre = %s AND m.estado = 1
        """
        row = self.__ejecutar_consulta(sql, (nombre_rol, id_usuario, nombre_modulo), un_solo_registro=True)
        if not row:
            return None
        return {
            accion: row[f'usuario_{accion}'] if row[f'usuario_{accion}'] is not None else row[accion]
            for accion in ('puede_ver', 'puede_crear', 'puede_editar', 'puede_eliminar')
        }

    def __obtener_permisos_efectivos_db(self, nombre_rol, id_usuario):
        sql = """
            SELECT m.nombre,
                   COALESCE(up.puede_ver, rp.puede_ver, 0) AS puede_ver,
                   COALESCE(up.puede_crear, rp.puede_crear, 0) AS puede_crear,
                   COALESCE(up.puede_editar, rp.puede_editar, 0) AS puede_editar,
                   COALESCE(up.puede_eliminar, rp.puede_eliminar, 0) AS puede_eliminar
            FROM modulos m
            LEFT JOIN roles r ON r.nombre = %s
            LEFT JOIN roles_permisos rp
                   ON rp.id_rol = r.id_rol AND rp.id_modulo = m.id_modulo
                  AND rp.estado = 1
            LEFT JOIN usuarios_permisos up
                   ON up.id_usuario = %s AND up.id_modulo = m.id_modulo
                  AND up.estado = 1
            WHERE m.estado = 1
            ORDER BY m.orden ASC, m.id_modulo ASC
        """
        return self.__ejecutar_consulta(sql, (nombre_rol, id_usuario))

    def __obtener_permisos_usuario_db(self, id_usuario):
        sql = """
            SELECT m.nombre, up.id_modulo, up.puede_ver,
                   up.puede_crear, up.puede_editar, up.puede_eliminar
            FROM usuarios_permisos up
            JOIN modulos m ON m.id_modulo = up.id_modulo
            WHERE up.id_usuario = %s AND up.estado = 1
              AND m.estado = 1
        """
        return self.__ejecutar_consulta(sql, (id_usuario,))

    def __guardar_permisos_usuario_db(self, id_usuario, permisos):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return False
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE usuarios_permisos SET estado = 0 WHERE id_usuario = %s",
                (id_usuario,))
            for permiso in permisos:
                cursor.execute(
                    """INSERT INTO usuarios_permisos
                         (id_usuario, id_modulo, puede_ver, puede_crear,
                          puede_editar, puede_eliminar, estado)
                                              VALUES (%s, %s, %s, %s, %s, %s, 1)
                                              ON DUPLICATE KEY UPDATE
                                                  puede_ver = VALUES(puede_ver), puede_crear = VALUES(puede_crear),
                                                  puede_editar = VALUES(puede_editar), puede_eliminar = VALUES(puede_eliminar),
                                                  estado = 1""",
                    (id_usuario, permiso.get('id_modulo'),
                     int(bool(permiso.get('puede_ver'))),
                     int(bool(permiso.get('puede_crear'))),
                     int(bool(permiso.get('puede_editar'))),
                     int(bool(permiso.get('puede_eliminar')))))
            conexion.commit()
            return True
        except Exception as e:
            if conexion:
                conexion.rollback()
            print(f"[RolPermisoModel] Error guardando permisos usuario: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __guardar_permisos_db(self, id_rol, permisos):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_seguridad()
            if not conexion:
                return False
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE roles_permisos SET estado = 0 WHERE id_rol = %s", (id_rol,))
            for p in permisos:
                cursor.execute(
                    """INSERT INTO roles_permisos
                         (id_rol, id_modulo, puede_ver, puede_crear, puede_editar, puede_eliminar, estado)
                                              VALUES (%s, %s, %s, %s, %s, %s, 1)
                                              ON DUPLICATE KEY UPDATE
                                                  puede_ver = VALUES(puede_ver), puede_crear = VALUES(puede_crear),
                                                  puede_editar = VALUES(puede_editar), puede_eliminar = VALUES(puede_eliminar),
                                                  estado = 1""",
                    (id_rol, p.get('id_modulo'),
                     int(bool(p.get('puede_ver'))),
                     int(bool(p.get('puede_crear'))),
                     int(bool(p.get('puede_editar'))),
                     int(bool(p.get('puede_eliminar')))))
            conexion.commit()
            return True
        except Exception as e:
            if conexion:
                conexion.rollback()
            print(f"[RolPermisoModel] Error guardando permisos: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def obtener_por_rol(self, id_rol):
        """Retorna lista de {id_modulo, nombre, url, tipo, icono,
        puede_ver, puede_crear, puede_editar, puede_eliminar}."""
        return self.__obtener_por_rol_db(id_rol)

    def obtener_nombres_modulos_por_rol(self, nombre_rol):
        """Retorna una lista de nombres de módulos que el rol puede ver."""
        return self.__obtener_nombres_modulos_por_rol_db(nombre_rol)

    def obtener_permiso(self, nombre_rol, id_usuario, nombre_modulo):
        """Obtiene el permiso efectivo de un usuario sobre un módulo."""
        return self.__obtener_permiso_db(nombre_rol, id_usuario, nombre_modulo)

    def obtener_permisos_efectivos(self, nombre_rol, id_usuario):
        """Retorna los permisos efectivos de todos los módulos activos."""
        return self.__obtener_permisos_efectivos_db(nombre_rol, id_usuario)

    def obtener_permisos_usuario(self, id_usuario):
        """Retorna las excepciones de permisos asignadas directamente a un usuario."""
        return self.__obtener_permisos_usuario_db(id_usuario)

    def guardar_permisos_usuario(self, id_usuario, permisos):
        """Reemplaza las excepciones directas de un usuario en una transacción."""
        return self.__guardar_permisos_usuario_db(id_usuario, permisos)

    def guardar_permisos(self, id_rol, permisos):
        """
        Reemplaza (borrado lógico + reinserción) los permisos de un rol.
        permisos: lista de dicts {id_modulo, puede_ver, puede_crear,
                                  puede_editar, puede_eliminar}.
        Transacción atómica: se abre, se borra lo previo y se inserta todo.
        """
        return self.__guardar_permisos_db(id_rol, permisos)


class _SeguridadDatabase:
    """Acceso a la base `invilara_seguridad` para tareas de esquema.

    Aísla la obtención de conexión en un único punto (SRP) y permite
    sustituirla en pruebas sin acoplar los modelos a la infraestructura.
    """

    @staticmethod
    def obtener_conexion_seguridad():
        """Devuelve una conexión segura o ``None`` si no está disponible."""
        return connectionBD_invilara_seguridad()


def asegurar_tabla_permisos_usuario():
    """Garantiza el esquema base de permisos por usuario.

    Crea la tabla ``usuarios_permisos`` si no existe y siembra el módulo de
    seguridad y el permiso total del Super Usuario. Es idempotente y tolera
    fallos de conexión o de DDL sin interrumpir el arranque de la aplicación.
    """
    conexion = _SeguridadDatabase.obtener_conexion_seguridad()
    if not conexion:
        return

    cursor = None
    try:
        cursor = conexion.cursor()
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS usuarios_permisos (
                   id_usuario_permiso INT NOT NULL AUTO_INCREMENT,
                   id_usuario INT NOT NULL,
                   id_modulo INT NOT NULL,
                   puede_ver TINYINT(1) NOT NULL DEFAULT 0,
                   puede_crear TINYINT(1) NOT NULL DEFAULT 0,
                   puede_editar TINYINT(1) NOT NULL DEFAULT 0,
                   puede_eliminar TINYINT(1) NOT NULL DEFAULT 0,
                   estado TINYINT(1) NOT NULL DEFAULT 1,
                   PRIMARY KEY (id_usuario_permiso),
                   UNIQUE KEY uk_usuario_modulo (id_usuario, id_modulo)
               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
        )
        cursor.execute(
            """INSERT INTO modulos
                   (id_modulo, nombre, descripcion, url, tipo, icono, orden, estado)
               VALUES (19, 'roles_permisos',
                       'Administración de roles, módulos y permisos.',
                       '/gestionar-permisos', 'CRUD', 'bi-shield-lock-fill', 19, 1)
               ON DUPLICATE KEY UPDATE nombre = VALUES(nombre)"""
        )
        cursor.execute(
            """INSERT IGNORE INTO roles_permisos
                   (id_rol, id_modulo, puede_ver, puede_crear,
                    puede_editar, puede_eliminar, estado)
               VALUES (1, 19, 1, 1, 1, 1, 1)"""
        )
        conexion.commit()
    except Exception as e:
        if conexion:
            try:
                conexion.rollback()
            except Exception:
                pass
        print(f"[ModelSeguridad] No se pudo asegurar permisos de usuario: {e}")
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()