import os
import logging
import threading
import mysql.connector
import mysql.connector.pooling
from mysql.connector import Error

# ---------------------------------------------------------------------------
# Logger dedicado
# ---------------------------------------------------------------------------
_logger = logging.getLogger('invisap.db')

# ---------------------------------------------------------------------------
# Carga de variables de entorno desde .env
# ---------------------------------------------------------------------------
def _load_env():
    """Carga variables de entorno desde el archivo .env del proyecto."""
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

_load_env()

def _get_env(key, default=''):
    """Obtiene una variable de entorno o retorna el valor por defecto."""
    val = os.getenv(key, '')
    return val if val else default


# ---------------------------------------------------------------------------
# Configuración de BD
# ---------------------------------------------------------------------------
def _base_config(db_name_env='DB_NAME', db_name_default='invilara'):
    """Configuración base de conexión con timeouts y charset seguros."""
    return {
        'host':             os.getenv('DB_HOST', 'localhost'),
        'port':             int(os.getenv('DB_PORT', '3306')),
        'user':             os.getenv('DB_USER', 'root'),
        'password':         os.getenv('DB_PASSWORD', ''),
        'database':         os.getenv(db_name_env, db_name_default),
        'charset':          'utf8mb4',
        'use_unicode':      True,
        'auth_plugin':      _get_env('DB_AUTH_PLUGIN', 'mysql_native_password'),
        'connect_timeout':  int(os.getenv('DB_CONNECT_TIMEOUT', '5')),
        'connection_timeout': int(os.getenv('DB_QUERY_TIMEOUT', '10')),
    }

def get_db_config():
    """Retorna la configuración de conexión de la BD principal (compatibilidad)."""
    cfg = _base_config()
    cfg.update({
        'pool_name':          'invilara_pool',
        'pool_size':          int(os.getenv('DB_POOL_SIZE', '10')),
        'pool_reset_session': True,
    })
    return cfg


# ---------------------------------------------------------------------------
# Pool singleton con inicialización thread-safe
# ---------------------------------------------------------------------------
_pool_lock = threading.Lock()
_pool_main = None
_pool_seg = None

def _get_pool_main():
    global _pool_main
    if _pool_main is None:
        with _pool_lock:
            if _pool_main is None:
                cfg = _base_config('DB_NAME', 'invilara')
                _pool_main = mysql.connector.pooling.MySQLConnectionPool(
                    pool_name='invilara_pool',
                    pool_size=int(os.getenv('DB_POOL_SIZE', '10')),
                    pool_reset_session=True,
                    **cfg,
                )
                _logger.info('Pool BD principal inicializado (size=%s)', os.getenv('DB_POOL_SIZE', '10'))
    return _pool_main

def _get_pool_seg():
    global _pool_seg
    if _pool_seg is None:
        with _pool_lock:
            if _pool_seg is None:
                cfg = _base_config('DB_NAME_SEGURIDAD', 'invilara_seguridad')
                _pool_seg = mysql.connector.pooling.MySQLConnectionPool(
                    pool_name='invilara_seguridad_pool',
                    pool_size=int(os.getenv('DB_POOL_SIZE', '10')),
                    pool_reset_session=True,
                    **cfg,
                )
                _logger.info('Pool BD seguridad inicializado')
    return _pool_seg


# ---------------------------------------------------------------------------
# API pública de conexión
# ---------------------------------------------------------------------------
def connectionBD():
    try:
        conn = _get_pool_main().get_connection()
        conn.ping(reconnect=True, attempts=3, delay=1)
        return conn
    except Error as exc:
        _logger.error('Error obteniendo conexión del pool principal: %s', exc)
        raise Error(f'Error al conectar con la base de datos: {exc}') from exc

def connectionBD_invilara():
    try:
        return connectionBD()
    except Exception as exc:
        _logger.warning('conexión BD principal no disponible: %s', exc)
        return None

def connectionBD_seguridad():
    try:
        conn = _get_pool_seg().get_connection()
        conn.ping(reconnect=True, attempts=3, delay=1)
        return conn
    except Error as exc:
        _logger.error('Error obteniendo conexión del pool seguridad: %s', exc)
        raise Error(f'Error al conectar con la base de datos: {exc}') from exc

def connectionBD_invilara_seguridad():
    try:
        return connectionBD_seguridad()
    except Exception as exc:
        _logger.warning('conexión BD seguridad no disponible: %s', exc)
        return None


# ---------------------------------------------------------------------------
# Clase ConexionBD
# ---------------------------------------------------------------------------
class ConexionBD:
    @staticmethod
    def configuracion_db():
        return get_db_config()
    @staticmethod
    def obtener_conexion():
        return connectionBD_invilara()
    @staticmethod
    def obtener_conexion_estricta():
        return connectionBD()
    @staticmethod
    def obtener_conexion_seguridad():
        return connectionBD_seguridad()
    @staticmethod
    def obtener_conexion_seguridad_segura():
        return connectionBD_invilara_seguridad()


# Aliases
ConexionBD_seguridad = ConexionBD.obtener_conexion_seguridad
ConexionBD_invilara = ConexionBD.obtener_conexion
ConexionBD_invilara_seguridad = ConexionBD.obtener_conexion_seguridad_segura
