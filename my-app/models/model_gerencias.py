"""
GerenciaModel — Modelo SOLID/POO para gestión de gerencias.
Implementa encapsulamiento, validaciones Regex, borrado lógico y herencia de BaseModel.
"""

import re
from models.base_model import BaseModel


class GerenciaModel(BaseModel):
    """Repositorio de gerencias con validación y encapsulamiento."""

    _RE_NOMBRE = re.compile(r'^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{3,100}$', re.UNICODE)
    _RE_DIRECCION = re.compile(r'^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{5,200}$', re.UNICODE)

    def __init__(self):
        # --- Atributos PRIVADOS para encapsulamiento (POO) ---
        self.__id_gerencias = None
        self.__nombre_gerencia = None
        self.__direccion_gerencia = None
        self.__informe_avance_obra_id_informe = None
        self.__estado = 1
        self.__asegurar_tabla_gerencias()

    # ========== GETTERS Y SETTERS (Encapsulamiento) ==========

    def get_id_gerencias(self):
        return self.__id_gerencias

    def set_id_gerencias(self, valor):
        if valor is not None and (not isinstance(valor, int) or valor <= 0):
            raise ValueError("ID de gerencia debe ser un entero positivo.")
        self.__id_gerencias = valor

    def get_nombre_gerencia(self):
        return self.__nombre_gerencia

    def set_nombre_gerencia(self, valor):
        if not self._validar_nombre(valor):
            raise ValueError("Nombre de gerencia inválido. Mínimo 3, máximo 100 caracteres.")
        self.__nombre_gerencia = self._limpiar_texto(valor, 100)

    def get_direccion_gerencia(self):
        return self.__direccion_gerencia

    def set_direccion_gerencia(self, valor):
        if not self._validar_direccion(valor):
            raise ValueError("Dirección de gerencia inválida. Mínimo 5, máximo 200 caracteres.")
        self.__direccion_gerencia = self._limpiar_texto(valor, 200)

    def get_informe_avance_obra_id_informe(self):
        return self.__informe_avance_obra_id_informe

    def set_informe_avance_obra_id_informe(self, valor):
        if not isinstance(valor, int) or valor <= 0:
            raise ValueError("ID de informe debe ser un entero positivo.")
        self.__informe_avance_obra_id_informe = valor

    def get_estado(self):
        return self.__estado

    def set_estado(self, valor):
        if valor not in (0, 1):
            raise ValueError("Estado debe ser 0 (inactivo) o 1 (activo).")
        self.__estado = valor

    # ========== MÉTODOS PRIVADOS DE VALIDACIÓN ==========

    def _validar_nombre(self, valor):
        return bool(self._RE_NOMBRE.match(str(valor or '').strip()))

    def _validar_direccion(self, valor):
        return bool(self._RE_DIRECCION.match(str(valor or '').strip()))

    def _validar_para_persistencia(self):
        if not self._validar_nombre(self.__nombre_gerencia):
            raise ValueError("Nombre de gerencia inválido.")
        if not self._validar_direccion(self.__direccion_gerencia):
            raise ValueError("Dirección de gerencia inválida.")
        if not isinstance(self.__informe_avance_obra_id_informe, int) or self.__informe_avance_obra_id_informe <= 0:
            raise ValueError("ID de informe inválido.")

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __asegurar_tabla_gerencias(self):
        try:
            conexion = self.obtener_conexion_estricta()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS `gerencias` (
                        `id_gerencias` int NOT NULL AUTO_INCREMENT,
                        `nombre_gerencia` varchar(100) NOT NULL,
                        `direccion_gerencia` varchar(100) NOT NULL,
                        `informe_avance_obra_id_informe` int NOT NULL,
                        `estado` tinyint NOT NULL DEFAULT 1,
                        PRIMARY KEY (`id_gerencias`)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
                """)
                cursor.execute("SHOW COLUMNS FROM `gerencias` LIKE 'estado'")
                if not cursor.fetchone():
                    cursor.execute("ALTER TABLE `gerencias` ADD COLUMN `estado` tinyint NOT NULL DEFAULT 1")
                conexion.commit()
                cursor.close()
                conexion.close()
        except Exception as e:
            print(f"[DB] No se pudo asegurar tabla gerencias: {e}")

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
            print(f"[GerenciaModel] Error en consulta: {e}")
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
            conexion = self.obtener_conexion_estricta()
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
            print(f"[GerenciaModel] Error en modificación: {e}")
            if conexion:
                conexion.rollback()
            return 0 if retornar_rowcount else (None if retornar_lastrowid else False)
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def __registrar_gerencia_db(self):
        self._validar_para_persistencia()
        sql = "INSERT INTO gerencias (nombre_gerencia, direccion_gerencia, informe_avance_obra_id_informe, estado) VALUES (%s, %s, %s, %s)"
        valores = (self.__nombre_gerencia, self.__direccion_gerencia, self.__informe_avance_obra_id_informe, self.__estado)
        nuevo_id = self.__ejecutar_modificacion(sql, valores, retornar_lastrowid=True)
        if nuevo_id:
            self.__id_gerencias = nuevo_id
        return nuevo_id

    def __actualizar_gerencia_db(self):
        self._validar_para_persistencia()
        sql = """UPDATE gerencias 
                 SET nombre_gerencia = %s, 
                     direccion_gerencia = %s, 
                     informe_avance_obra_id_informe = %s,
                     estado = %s
                 WHERE id_gerencias = %s"""
        valores = (self.__nombre_gerencia, self.__direccion_gerencia, self.__informe_avance_obra_id_informe, self.__estado, self.__id_gerencias)
        return self.__ejecutar_modificacion(sql, valores, retornar_rowcount=True)

    def __eliminar_gerencia_db(self):
        sql = "DELETE FROM gerencias WHERE id_gerencias = %s"
        return self.__ejecutar_modificacion(sql, (self.__id_gerencias,), retornar_rowcount=True)

    def __obtener_todas_las_gerencias_db(self):
        sql = """
            SELECT g.*, i.tipo_obras 
            FROM gerencias g
            INNER JOIN informe_avance_obra i ON g.informe_avance_obra_id_informe = i.id_informe
            WHERE g.estado = 1
            ORDER BY g.id_gerencias DESC
        """
        return self.__ejecutar_consulta(sql)

    def __obtener_informes_disponibles_db(self):
        sql = "SELECT id_informe, tipo_informe FROM informe_avance_obra WHERE estado_registro = 1"
        return self.__ejecutar_consulta(sql)

    def __validar_informe_existe_db(self, id_informe):
        sql = "SELECT 1 FROM informe_avance_obra WHERE id_informe = %s AND estado_registro = 1 LIMIT 1"
        return self.__ejecutar_consulta(sql, (id_informe,), un_solo_registro=True) is not None

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def registrar(self, data):
        """Método público para registrar una gerencia."""
        try:
            self.set_nombre_gerencia(data.get('nombre_gerencia'))
            self.set_direccion_gerencia(data.get('direccion_gerencia'))
            self.set_informe_avance_obra_id_informe(data.get('informe_avance_obra_id_informe'))
            
            if not self.__validar_informe_existe_db(self.__informe_avance_obra_id_informe):
                raise ValueError("El informe seleccionado no existe o está inactivo.")
            
            return self.__registrar_gerencia_db()
        except ValueError as ve:
            print(f"Error de validación: {ve}")
            raise ve
        except Exception as e:
            print(f"Error fatal en el modelo al insertar: {e}")
            return None

    def actualizar(self, data):
        """Método público para actualizar una gerencia."""
        try:
            self.set_id_gerencias(data.get('id_gerencias'))
            self.set_nombre_gerencia(data.get('nombre_gerencia'))
            self.set_direccion_gerencia(data.get('direccion_gerencia'))
            self.set_informe_avance_obra_id_informe(data.get('informe_avance_obra_id_informe'))
            
            if not self.__validar_informe_existe_db(self.__informe_avance_obra_id_informe):
                raise ValueError("El informe seleccionado no existe o está inactivo.")
            
            return self.__actualizar_gerencia_db()
        except ValueError as ve:
            print(f"Error de validación: {ve}")
            raise ve
        except Exception as e:
            print(f"Error al actualizar: {e}")
            return False

    def eliminar(self, id_gerencia):
        """Método público para eliminar una gerencia (borrado físico)."""
        try:
            self.set_id_gerencias(id_gerencia)
            return self.__eliminar_gerencia_db()
        except ValueError as ve:
            print(f"Error de validación: {ve}")
            raise ve
        except Exception as e:
            print(f"Error al eliminar: {e}")
            return False

    def obtener_todas(self):
        """Método público para obtener todas las gerencias activas."""
        return self.__obtener_todas_las_gerencias_db()

    def obtener_informes_disponibles(self):
        """Método público para obtener informes disponibles."""
        return self.__obtener_informes_disponibles_db()