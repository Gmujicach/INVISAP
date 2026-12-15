"""
NotificacionModel — Modelo para la tabla `notificaciones`.

Las notificaciones son por usuario (destinatario) y se usan en el "campanita"
del panel. La tabla se crea automáticamente (CREATE TABLE IF NOT EXISTS) la
primera vez que se usa, sobre la base de datos de seguridad (donde vive
la tabla `usuarios`).

Principios: SQL parametrizado, validación de entrada y cierre seguro de
conexiones.
"""
import re
from datetime import datetime
from models.base_model import BaseModel


class NotificacionModel(BaseModel):
    """Repositorio de la tabla notificaciones."""

    _RE_TEXTO = re.compile(r"^[\w\s\.\,\-\#\(\)áéíóúÁÉÍÓÚñÑ/:]{1,200}$", re.UNICODE)
    _RE_MODULO = re.compile(r"^[\w\s\-áéíóúÁÉÍÓÚñÑ]{1,30}$", re.UNICODE)

    # -----------------------------------------------------------------
    # Conexión y aseguramiento de tabla
    # -----------------------------------------------------------------
    @staticmethod
    def _con():
        return NotificacionModel.obtener_conexion_seguridad()

    def _asegurar_tabla(self):
        """Crea la tabla notificaciones si no existe y asegura columnas nuevas."""
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS notificaciones (
                    id_notificacion INT AUTO_INCREMENT PRIMARY KEY,
                    usuarios_id_usuarios INT NOT NULL DEFAULT 0,
                    modulo VARCHAR(30) NOT NULL DEFAULT 'General',
                    titulo VARCHAR(120) NOT NULL DEFAULT '',
                    mensaje VARCHAR(255) NOT NULL DEFAULT '',
                    enlace VARCHAR(255) NULL,
                    leida TINYINT(1) NOT NULL DEFAULT 0,
                    creado_por VARCHAR(60) NULL,
                    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_notif_usuario (usuarios_id_usuarios, leida)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
            )
            cursor.execute("SHOW COLUMNS FROM notificaciones LIKE 'creado_por_id'")
            if cursor.fetchone() is None:
                cursor.execute("ALTER TABLE notificaciones ADD COLUMN creado_por_id INT NULL AFTER creado_por, ADD COLUMN creado_por_avatar VARCHAR(255) NULL AFTER creado_por_id")
            conn.commit()
        except Exception as e:
            print(f"[NotificacionModel._asegurar_tabla] Error: {e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    # -----------------------------------------------------------------
    # SQL privado
    # -----------------------------------------------------------------
    def _sql_crear(self, id_usuario, modulo, titulo, mensaje, enlace, creado_por, creado_por_id=None, creado_por_avatar=None):
        conn = cursor = None
        try:
            self._asegurar_tabla()
            conn = self._con()
            if conn is None:
                return False
            cursor = conn.cursor()
            sql = """
                INSERT INTO notificaciones
                    (usuarios_id_usuarios, modulo, titulo, mensaje, enlace, leida, creado_por, creado_por_id, creado_por_avatar, fecha)
                VALUES (%s, %s, %s, %s, %s, 0, %s, %s, %s, %s)
            """
            cursor.execute(sql, (
                int(id_usuario) if str(id_usuario).isdigit() else 0,
                modulo[:30],
                titulo[:120],
                mensaje[:255],
                (enlace or '')[:255],
                (creado_por or '')[:60],
                int(creado_por_id) if str(creado_por_id).isdigit() else None,
                (creado_por_avatar or '')[:255] if creado_por_avatar else None,
                datetime.now()
            ))
            conn.commit()
            return True
        except Exception as e:
            print(f"[NotificacionModel._sql_crear] Error: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_listar(self, id_usuario, limit=20):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return []
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT id_notificacion, modulo, titulo, mensaje, enlace,
                       leida, creado_por, creado_por_id, creado_por_avatar, fecha
                FROM notificaciones
                WHERE usuarios_id_usuarios = %s
                ORDER BY leida ASC, fecha DESC
                LIMIT %s
            """
            cursor.execute(sql, (int(id_usuario), int(limit)))
            return cursor.fetchall()
        except Exception as e:
            print(f"[NotificacionModel._sql_listar] Error: {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_contar_no_leidas(self, id_usuario):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return 0
            cursor = conn.cursor()
            sql = """
                SELECT COUNT(*) AS total
                FROM notificaciones
                WHERE usuarios_id_usuarios = %s AND leida = 0
            """
            cursor.execute(sql, (int(id_usuario),))
            fila = cursor.fetchone()
            if isinstance(fila, dict):
                return int(fila.get('total', 0))
            return int(fila[0]) if fila else 0
        except Exception as e:
            print(f"[NotificacionModel._sql_contar_no_leidas] Error: {e}")
            return 0
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_marcar_leida(self, id_notificacion, id_usuario):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return False
            cursor = conn.cursor()
            sql = """
                UPDATE notificaciones
                SET leida = 1
                WHERE id_notificacion = %s AND usuarios_id_usuarios = %s
            """
            cursor.execute(sql, (int(id_notificacion), int(id_usuario)))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"[NotificacionModel._sql_marcar_leida] Error: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_marcar_todas(self, id_usuario):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return False
            cursor = conn.cursor()
            sql = """
                UPDATE notificaciones
                SET leida = 1
                WHERE usuarios_id_usuarios = %s AND leida = 0
            """
            cursor.execute(sql, (int(id_usuario),))
            conn.commit()
            return True
        except Exception as e:
            print(f"[NotificacionModel._sql_marcar_todas] Error: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_eliminar(self, id_notificacion, id_usuario):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return False
            cursor = conn.cursor()
            sql = """
                DELETE FROM notificaciones
                WHERE id_notificacion = %s AND usuarios_id_usuarios = %s
            """
            cursor.execute(sql, (int(id_notificacion), int(id_usuario)))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"[NotificacionModel._sql_eliminar] Error: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_eliminar_todas(self, id_usuario):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return False
            cursor = conn.cursor()
            sql = """
                DELETE FROM notificaciones
                WHERE usuarios_id_usuarios = %s
            """
            cursor.execute(sql, (int(id_usuario),))
            conn.commit()
            return True
        except Exception as e:
            print(f"[NotificacionModel._sql_eliminar_todas] Error: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_ids_por_rol(self, rol):
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return []
            cursor = conn.cursor(dictionary=True)
            sql = "SELECT id_usuarios FROM usuarios WHERE rol = %s AND estado = 1"
            cursor.execute(sql, (rol,))
            return [int(r['id_usuarios']) for r in cursor.fetchall()]
        except Exception as e:
            print(f"[NotificacionModel._sql_ids_por_rol] Error: {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def _sql_ids_por_modulo(self, nombre_modulo):
        """IDs de usuarios activos cuyo permiso efectivo les permite ver/crear
        en el módulo indicado (permiso por rol, con override por usuario)."""
        conn = cursor = None
        try:
            conn = self._con()
            if conn is None:
                return []
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT DISTINCT u.id_usuarios
                FROM usuarios u
                JOIN modulos m ON m.nombre = %s AND m.estado = 1
                LEFT JOIN roles r ON r.nombre = u.rol AND r.estado = 1
                LEFT JOIN roles_permisos rp
                       ON rp.id_rol = r.id_rol AND rp.id_modulo = m.id_modulo AND rp.estado = 1
                LEFT JOIN usuarios_permisos up
                       ON up.id_usuario = u.id_usuarios AND up.id_modulo = m.id_modulo AND up.estado = 1
                WHERE u.estado = 1
                  AND (
                        u.rol = 'Super Usuario'
                        OR COALESCE(up.puede_ver, rp.puede_ver, 0) = 1
                        OR COALESCE(up.puede_crear, rp.puede_crear, 0) = 1
                      )
            """
            cursor.execute(sql, (str(nombre_modulo).strip(),))
            return [int(r['id_usuarios']) for r in cursor.fetchall()]
        except Exception as e:
            print(f"[NotificacionModel._sql_ids_por_modulo] Error: {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    # -----------------------------------------------------------------
    # Métodos públicos (fachada)
    # -----------------------------------------------------------------
    def crear(self, id_usuario, modulo, titulo, mensaje, enlace=None, creado_por=None, creado_por_id=None, creado_por_avatar=None):
        modulo = str(modulo or 'General').strip()[:30]
        titulo = str(titulo or '').strip()[:120]
        mensaje = str(mensaje or '').strip()[:255]
        if not titulo:
            return False
        return self._sql_crear(id_usuario, modulo, titulo, mensaje, enlace, creado_por, creado_por_id, creado_por_avatar)

    def listar(self, id_usuario, limit=20):
        return self._sql_listar(id_usuario, limit)

    def contar_no_leidas(self, id_usuario):
        try:
            return self._sql_contar_no_leidas(int(id_usuario))
        except (TypeError, ValueError):
            return 0

    def marcar_leida(self, id_notificacion, id_usuario):
        return self._sql_marcar_leida(id_notificacion, id_usuario)

    def marcar_todas(self, id_usuario):
        return self._sql_marcar_todas(id_usuario)

    def eliminar(self, id_notificacion, id_usuario):
        return self._sql_eliminar(id_notificacion, id_usuario)

    def eliminar_todas(self, id_usuario):
        return self._sql_eliminar_todas(id_usuario)

    def ids_por_rol(self, rol):
        return self._sql_ids_por_rol(rol)

    def ids_por_modulo(self, nombre_modulo):
        return self._sql_ids_por_modulo(nombre_modulo)


# -----------------------------------------------------------------
# Funciones auxiliares (fachada global) para usar desde cualquier
# controlador sin instanciar el modelo.
# -----------------------------------------------------------------
def notificar(id_usuario, modulo, titulo, mensaje, enlace=None, creado_por=None, creado_por_id=None, creado_por_avatar=None):
    """Crea una notificación para un usuario específico."""
    return NotificacionModel().crear(id_usuario, modulo, titulo, mensaje, enlace, creado_por, creado_por_id, creado_por_avatar)


def _es_excluido(uid, excluir_id):
    if excluir_id is None:
        return False
    try:
        return int(uid) == int(excluir_id)
    except (TypeError, ValueError):
        return False


def notificar_a_rol(rol, modulo, titulo, mensaje, enlace=None, creado_por=None, creado_por_id=None, creado_por_avatar=None, excluir_id=None):
    """Crea una notificación para todos los usuarios con el rol indicado."""
    modelo = NotificacionModel()
    creadas = 0
    vistos = set()
    for uid in modelo.ids_por_rol(rol):
        if uid in vistos or _es_excluido(uid, excluir_id):
            continue
        vistos.add(uid)
        if modelo.crear(uid, modulo, titulo, mensaje, enlace, creado_por, creado_por_id, creado_por_avatar):
            creadas += 1
    return creadas


def notificar_a_roles(roles, modulo, titulo, mensaje, enlace=None, creado_por=None, creado_por_id=None, creado_por_avatar=None, excluir_id=None):
    """Crea una notificación para todos los usuarios de varios roles.
    Si se indica excluir_id, omite a ese usuario (p. ej. el autor de la acción)."""
    modelo = NotificacionModel()
    creadas = 0
    vistos = set()
    for rol in roles or []:
        for uid in modelo.ids_por_rol(rol):
            if uid in vistos or _es_excluido(uid, excluir_id):
                continue
            vistos.add(uid)
            if modelo.crear(uid, modulo, titulo, mensaje, enlace, creado_por, creado_por_id, creado_por_avatar):
                creadas += 1
    return creadas


def notificar_a_modulo(nombre_modulo, modulo, titulo, mensaje, enlace=None, creado_por=None, creado_por_id=None, creado_por_avatar=None, excluir_id=None):
    """Notifica a los usuarios con permiso efectivo en `nombre_modulo`.

    Es la vía del flujo entre módulos (p. ej. al crearse una solicitud se
    notifica a quienes pueden actuar en Proyectos), respetando los permisos
    configurados en roles_permisos/usuarios_permisos. Devuelve el conteo.
    """
    modelo = NotificacionModel()
    creadas = 0
    vistos = set()
    for uid in modelo.ids_por_modulo(nombre_modulo):
        if uid in vistos or _es_excluido(uid, excluir_id):
            continue
        vistos.add(uid)
        if modelo.crear(uid, modulo, titulo, mensaje, enlace, creado_por, creado_por_id, creado_por_avatar):
            creadas += 1
    return creadas
