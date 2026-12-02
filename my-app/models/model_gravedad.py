"""
GravedadObraModel — Modelo SOLID/POO para gestión de gravedades de obra.
Implementa encapsulamiento, validaciones Regex, borrado lógico y herencia de BaseModel.
"""

import re
from models.base_model import BaseModel


class GravedadObraModel(BaseModel):
    """Repositorio de gravedades de obra con validación y encapsulamiento."""

    _RE_NIVEL = re.compile(r'^[A-Za-zÁÉÍÓÚáéíóúÑñ\s]{3,20}$')
    _CRITICIDAD_MIN = 0
    _CRITICIDAD_MAX = 100

    def __init__(self, nivel_gravedad=None, criticidad=None, estado=1, id_gravedad=None):
        # --- Atributos PRIVADOS para encapsulamiento (POO) ---
        self.__id_gravedad = id_gravedad
        self.__nivel_gravedad = nivel_gravedad
        self.__criticidad = criticidad
        self.__estado = estado
        self.__asegurar_tabla_gravedad()

    # ========== GETTERS Y SETTERS (Encapsulamiento) ==========

    def get_id_gravedad(self):
        return self.__id_gravedad

    def set_id_gravedad(self, valor):
        if valor is not None and (not isinstance(valor, int) or valor <= 0):
            raise ValueError("ID de gravedad debe ser un entero positivo.")
        self.__id_gravedad = valor

    def get_nivel_gravedad(self):
        return self.__nivel_gravedad

    def set_nivel_gravedad(self, valor):
        if not self._validar_nivel_gravedad(valor):
            raise ValueError("Formato de gravedad inválido. Solo letras y espacios (3-20 caracteres).")
        self.__nivel_gravedad = str(valor).strip()

    def get_criticidad(self):
        return self.__criticidad

    def set_criticidad(self, valor):
        try:
            v = int(float(valor))
        except (TypeError, ValueError):
            raise ValueError("La criticidad debe ser un número entero entre 0 y 100.")
        if not (self._CRITICIDAD_MIN <= v <= self._CRITICIDAD_MAX):
            raise ValueError("La criticidad debe estar entre 0 y 100.")
        self.__criticidad = v

    def get_estado(self):
        return self.__estado

    def set_estado(self, valor):
        if valor not in (0, 1):
            raise ValueError("Estado debe ser 0 (inactivo) o 1 (activo).")
        self.__estado = valor

    # ========== MÉTODOS PRIVADOS DE VALIDACIÓN ==========

    def _validar_nivel_gravedad(self, valor):
        return bool(self._RE_NIVEL.match(str(valor or '').strip()))

    def _normalizar_nivel(self, nivel):
        nivel = (nivel or '').strip().lower()
        if nivel in ('baja', 'bajo'):
            return 'Bajo'
        elif nivel in ('media', 'alto'):
            return 'Alto'
        return nivel.capitalize()

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __asegurar_tabla_gravedad(self):
        try:
            conexion = self.obtener_conexion_estricta()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("SHOW COLUMNS FROM gravedad_obra LIKE 'estado'")
                if not cursor.fetchone():
                    cursor.execute("ALTER TABLE gravedad_obra ADD COLUMN estado TINYINT NOT NULL DEFAULT 1")
                    conexion.commit()
                cursor.close()
                conexion.close()
        except Exception as e:
            print(f"[DB] No se pudo asegurar tabla gravedad_obra: {e}")

    def __ejecutar_consulta(self, sql, valores=None, un_solo_registro=False, dictionary=True):
        conexion = None
        cursor = None
        try:
            conexion = self.obtener_conexion_estricta()
            if not conexion:
                return None if un_solo_registro else []
            cursor = conexion.cursor(dictionary=dictionary)
            if valores:
                cursor.execute(sql, valores)
            else:
                cursor.execute(sql)
            return cursor.fetchone() if un_solo_registro else cursor.fetchall()
        except Exception as e:
            print(f"[GravedadObraModel] Error en consulta: {e}")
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
            conexion = self.obtener_conexion_estricta()
            if not conexion:
                return 0 if retornar_rowcount else False
            cursor = conexion.cursor()
            cursor.execute(sql, valores)
            conexion.commit()
            if retornar_rowcount:
                return cursor.rowcount > 0
            return True
        except Exception as e:
            print(f"[GravedadObraModel] Error en modificación: {e}")
            return 0 if retornar_rowcount else False
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __registrar_gravedad_db(self):
        sql = """INSERT INTO gravedad_obra (id_gravedad, nivel_gravedad, criticidad, estado)
                 VALUES (%s, %s, %s, %s)"""
        for _ in range(3):
            cursor = None
            conexion = None
            try:
                conexion = self.obtener_conexion_estricta()
                if not conexion:
                    raise RuntimeError('No se pudo conectar a la base de datos.')
                cursor = conexion.cursor()
                cursor.execute("SELECT COALESCE(MAX(id_gravedad), 0) + 1 AS siguiente_id FROM gravedad_obra")
                fila = cursor.fetchone()
                siguiente_id = fila[0] if fila else 1

                try:
                    cursor.execute(sql, (siguiente_id, self.__nivel_gravedad, self.__criticidad, self.__estado))
                    conexion.commit()
                    self.__id_gravedad = siguiente_id
                    return siguiente_id
                except Exception as e:
                    error_code = getattr(e, 'errno', None)
                    if error_code is None and e.args:
                        error_code = e.args[0]
                    if error_code != 1062:
                        raise
                    conexion.rollback()
            except Exception:
                if conexion:
                    conexion.rollback()
                raise
            finally:
                if cursor:
                    cursor.close()
                if conexion:
                    conexion.close()
        raise ValueError("No se pudo reservar un ID único para gravedad tras 3 intentos")

    def __consultar_activos_db(self):
        sql = ("SELECT id_gravedad, nivel_gravedad, criticidad, estado "
               "FROM gravedad_obra WHERE estado = 1 ORDER BY id_gravedad ASC")
        filas = self.__ejecutar_consulta(sql)
        if not filas:
            return []
        for f in filas:
            try:
                c = float(f.get('criticidad'))
                f['criticidad'] = int(round(c * 100)) if c <= 1 else int(c)
            except Exception:
                f['criticidad'] = 0
            f['nivel_gravedad'] = self._normalizar_nivel(f.get('nivel_gravedad'))
        return filas

    def __obtener_por_id_db(self, id_gravedad):
        sql = ("SELECT id_gravedad, nivel_gravedad, criticidad, estado "
               "FROM gravedad_obra WHERE id_gravedad = %s")
        fila = self.__ejecutar_consulta(sql, (id_gravedad,), un_solo_registro=True)
        if fila:
            try:
                c = float(fila.get('criticidad'))
                fila['criticidad'] = int(round(c * 100)) if c <= 1 else int(c)
            except Exception:
                fila['criticidad'] = 0
            fila['nivel_gravedad'] = self._normalizar_nivel(fila.get('nivel_gravedad'))
        return fila

    def __actualizar_gravedad_db(self):
        sql = """UPDATE gravedad_obra
                 SET nivel_gravedad = %s, criticidad = %s, estado = %s
                 WHERE id_gravedad = %s"""
        valores = (self.__nivel_gravedad, self.__criticidad, self.__estado, self.__id_gravedad)
        return self.__ejecutar_modificacion(sql, valores, retornar_rowcount=True)

    def __eliminar_gravedad_db(self):
        """Borrado lógico (estado = 0)."""
        sql = "UPDATE gravedad_obra SET estado = 0 WHERE id_gravedad = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_gravedad,), retornar_rowcount=True)

    def __validar_nivel_existente_db(self, excluir_id=None):
        if excluir_id:
            sql = ("SELECT 1 FROM gravedad_obra WHERE nivel_gravedad = %s "
                   "AND id_gravedad <> %s AND estado = 1 LIMIT 1")
            return self.__ejecutar_consulta(sql, (self.__nivel_gravedad, excluir_id), un_solo_registro=True) is not None
        else:
            sql = "SELECT 1 FROM gravedad_obra WHERE nivel_gravedad = %s AND estado = 1 LIMIT 1"
            return self.__ejecutar_consulta(sql, (self.__nivel_gravedad,), un_solo_registro=True) is not None

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def registrar(self):
        """Método público para registrar una gravedad."""
        return self.__registrar_gravedad_db()

    def consultar_activos(self):
        """Método público para consultar gravedades activas."""
        return self.__consultar_activos_db()

    def listar(self):
        """Alias público para listar gravedades activas."""
        return self.consultar_activos()

    def obtener_por_id(self, id_gravedad):
        """Método público para obtener gravedad por ID."""
        return self.__obtener_por_id_db(id_gravedad)

    def actualizar(self):
        """Método público para actualizar una gravedad."""
        return self.__actualizar_gravedad_db()

    def eliminar(self):
        """Método público para borrado lógico de una gravedad."""
        return self.__eliminar_gravedad_db()

    def validar_nivel_existente(self, excluir_id=None):
        """Método público para validar si el nivel ya existe."""
        return self.__validar_nivel_existente_db(excluir_id)

    # ========== ALIAS DE FACHADA (API pública simplificada) ==========

    def get_id(self):
        """Devuelve el identificador de la gravedad."""
        return self.__id_gravedad

    def registrar_gravedad(self):
        """Registra la gravedad y devuelve el ID insertado."""
        return self.__registrar_gravedad_db()

    def obtener_gravedad_por_id(self, id_gravedad):
        """Obtiene una gravedad por ID con criticidad y nivel normalizados."""
        return self.__obtener_por_id_db(id_gravedad)

    def actualizar_gravedad(self):
        """Actualiza la gravedad y confirma si hubo cambios."""
        return self.__actualizar_gravedad_db()

    def eliminar_gravedad(self):
        """Aplica borrado lógico y confirma si hubo cambios."""
        return self.__eliminar_gravedad_db()


GravedadModel = GravedadObraModel