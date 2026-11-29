"""
BaseModel — Funcionalidades comunes reutilizables para todos los modelos.
Centraliza limpieza de texto y ejecución de SQL con manejo automático de conexiones.
"""
import re
from conexion.conexionBD import ConexionBD


class BaseModel(ConexionBD):
    """Clase base con utilidades compartidas para modelos del sistema."""

    @staticmethod
    def _limpiar_texto(texto, max_len=255):
        if not isinstance(texto, str):
            texto = str(texto or '')
        return re.sub(r'[<>\'";\\]', '', texto).strip()[:max_len]

    @classmethod
    def _ejecutar_sql(cls, sql, params=None):
        conn = None
        cur = None
        try:
            conn = cls.obtener_conexion()
            if not conn:
                return None, None, None
            cur = conn.cursor()
            cur.execute(sql, params or ())
            return cur, conn, None
        except Exception as e:
            print(f"[BaseModel] Error ejecutando SQL: {e}")
            if conn:
                conn.rollback()
            if cur:
                cur.close()
            if conn:
                conn.close()
            return None, None, e

    @staticmethod
    def _cerrar_recursos(cur, conn):
        if cur:
            try:
                cur.close()
            except Exception as e:
                print(f"[BaseModel] Error cerrando cursor: {e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"[BaseModel] Error cerrando conexión: {e}")

    # Tablas permitidas para la validación genérica de existencia en vivo.
    # Solo se aceptan estas (lista blanca) para evitar inyección por nombre de tabla/columna.
    _TABLAS_EXISTENCIA = {
        'contratacion': 'id_contratacion',
        'obra': 'id_obra',
        'proyecto': 'codigo_proyecto',
        'empleados': 'id_empleados',
        'maquinaria': 'id_maquinaria',
        'informe_avance_obra': 'id_informe',
        'empresa': 'rif',
    }

    @classmethod
    def existe_activo(cls, tabla, valor):
        """Comprueba en vivo si un registro existe y está activo (estado = 1).

        Lista blanca de tablas/columnas (SRP: validación aislada del SQL de negocio).
        Si la tabla no tiene columna `estado`, se comprueba solo la existencia.
        Devuelve True/False.
        """
        tabla = str(tabla or '').strip()
        col = cls._TABLAS_EXISTENCIA.get(tabla)
        if not col:
            return False
        valor = str(valor or '').strip()
        if not valor:
            return False

        cur, conn, err = cls._ejecutar_sql(
            f"SHOW COLUMNS FROM `{tabla}` LIKE 'estado'"
        )
        if err or cur is None:
            return False
        try:
            tiene_estado = cur.fetchone() is not None
        finally:
            cls._cerrar_recursos(cur, conn)

        if tiene_estado:
            sql = f"SELECT 1 FROM `{tabla}` WHERE `{col}` = %s AND estado = 1 LIMIT 1"
        else:
            sql = f"SELECT 1 FROM `{tabla}` WHERE `{col}` = %s LIMIT 1"

        cur, conn, err = cls._ejecutar_sql(sql, (valor,))
        if err or cur is None:
            return False
        try:
            return cur.fetchone() is not None
        finally:
            cls._cerrar_recursos(cur, conn)
