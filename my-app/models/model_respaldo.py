"""
RespaldoModel — exporta y restaura dumps MySQL/MariaDB compatibles con phpMyAdmin.
Los metadatos de los respaldos se guardan en la base de datos de seguridad.
"""

import logging
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from models.base_model import BaseModel

logger = logging.getLogger(__name__)


class RespaldoModel(BaseModel):
    DIRECTORIO_PROYECTO = Path(__file__).resolve().parents[1]
    CARPETA_RESPALDOS = str(DIRECTORIO_PROYECTO / 'instance' / 'respaldos_bd')
    CARPETA_RESPALDOS_ANTERIOR = str(DIRECTORIO_PROYECTO / 'static' / 'respaldos_bd')
    BASES_DATOS = ('principal', 'seguridad')
    BASES_DATOS_IMPORTACION = ('principal', 'seguridad', 'ambas')

    def __init__(self):
        self.__carpeta_respaldos = self.CARPETA_RESPALDOS
        os.makedirs(self.__carpeta_respaldos, exist_ok=True)
        if self.__asegurar_tabla_seguridad():
            self.__migrar_respaldos_anteriores()

    def get_carpeta_respaldos(self):
        return self.__carpeta_respaldos

    def set_carpeta_respaldos(self, valor):
        self.__carpeta_respaldos = valor

    @staticmethod
    def __validar_base_datos(base_datos, permitir_ambas=False):
        permitidas = (
            RespaldoModel.BASES_DATOS_IMPORTACION
            if permitir_ambas else RespaldoModel.BASES_DATOS
        )
        base_datos = str(base_datos or '').strip().lower()
        if base_datos not in permitidas:
            raise ValueError('Seleccione una base de datos válida.')
        return base_datos

    def __asegurar_tabla_seguridad(self):
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            return False
        cur = conn.cursor()
        try:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS `administracion_respaldos` (
                    `id_respaldo` int(11) NOT NULL,
                    `fecha_respaldo` datetime NOT NULL,
                    `tamaño_respaldo` decimal(10,2) NOT NULL,
                    `usuarios_id_usuarios` int(11) NOT NULL,
                    `estado` tinyint(4) NOT NULL,
                    `nombre_archivo` varchar(255) NOT NULL DEFAULT '',
                    `descripcion` varchar(255) DEFAULT '',
                    `base_datos` varchar(32) NOT NULL DEFAULT 'principal',
                    PRIMARY KEY (`id_respaldo`, `usuarios_id_usuarios`),
                    KEY `fk_administracion_respaldos_usuarios_idx` (`usuarios_id_usuarios`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
                COMMENT='Tabla de administracion de respaldos.'
            """)
            columnas = (
                ('nombre_archivo', "ADD COLUMN `nombre_archivo` varchar(255) NOT NULL DEFAULT ''"),
                ('descripcion', "ADD COLUMN `descripcion` varchar(255) DEFAULT ''"),
                ('base_datos', "ADD COLUMN `base_datos` varchar(32) NOT NULL DEFAULT 'principal'"),
            )
            for nombre, definicion in columnas:
                cur.execute(
                    "SHOW COLUMNS FROM `administracion_respaldos` LIKE %s", (nombre,)
                )
                if cur.fetchone() is None:
                    cur.execute(f"ALTER TABLE `administracion_respaldos` {definicion}")

            cur.execute("SHOW COLUMNS FROM `administracion_respaldos` WHERE Field='tamaño_respaldo'")
            columna_tamano = cur.fetchone()
            if columna_tamano and 'decimal(4' in str(columna_tamano[1]).lower():
                cur.execute(
                    "ALTER TABLE `administracion_respaldos` "
                    "MODIFY `tamaño_respaldo` decimal(10,2) NOT NULL"
                )
            conn.commit()
            return True
        except Exception:
            logger.exception('No se pudo asegurar administracion_respaldos en la BD de seguridad.')
            return False
        finally:
            cur.close()
            conn.close()

    def __migrar_respaldos_anteriores(self):
        carpeta_anterior = Path(self.CARPETA_RESPALDOS_ANTERIOR)
        if not carpeta_anterior.is_dir():
            return
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            logger.warning('No se pudieron migrar respaldos antiguos: BD de seguridad no disponible.')
            return
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT `nombre_archivo` FROM `administracion_respaldos` "
                "WHERE `estado`=1"
            )
            nombres_archivos = [fila[0] for fila in (cur.fetchall() or [])]
        except Exception:
            logger.exception('No se pudieron consultar los nombres de respaldos antiguos.')
            return
        finally:
            cur.close()
            conn.close()

        for nombre in nombres_archivos:
            if (
                not nombre
                or os.path.basename(nombre) != nombre
                or Path(nombre).suffix.lower() not in {'.sql', '.zip'}
            ):
                continue
            origen = carpeta_anterior / nombre
            destino = Path(self.__carpeta_respaldos) / nombre
            if not origen.is_file() or origen.is_symlink() or destino.exists():
                continue
            try:
                shutil.copy2(origen, destino)
                if origen.stat().st_size != destino.stat().st_size:
                    destino.unlink()
                    raise OSError('La copia del respaldo quedó incompleta.')
                origen.unlink()
                logger.info('Respaldo antiguo migrado fuera de static: %s', nombre)
            except OSError:
                logger.exception('No se pudo migrar el respaldo antiguo %s.', nombre)

    def __siguiente_id(self):
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            raise RuntimeError('No se pudo conectar a la base de datos de seguridad.')
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT COALESCE(MAX(`id_respaldo`), 0) + 1 AS siguiente_id "
                "FROM `administracion_respaldos`"
            )
            fila = cur.fetchone()
            return fila[0] if fila else 1
        finally:
            cur.close()
            conn.close()

    def __guardar_en_seguridad(
        self, id_respaldo, nombre_archivo, tamano_bytes, descripcion, id_usuario,
        base_datos='principal'
    ):
        base_datos = self.__validar_base_datos(base_datos, permitir_ambas=True)
        tamano_mb = Decimal(str(round(tamano_bytes / (1024 * 1024), 2)))
        tamano_mb = min(tamano_mb, Decimal('99999999.99'))
        id_usuario = id_usuario or 1
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            raise RuntimeError('No se pudo conectar a la base de datos de seguridad.')
        cur = conn.cursor()
        try:
            if not self.__asegurar_tabla_seguridad():
                raise RuntimeError('No se pudo preparar la tabla de respaldos en Seguridad.')
            columnas = (
                "`id_respaldo`, `fecha_respaldo`, `tamaño_respaldo`, "
                "`usuarios_id_usuarios`, `estado`, `nombre_archivo`, `descripcion`, `base_datos`"
            )
            valores = (
                id_respaldo, datetime.now(), tamano_mb, id_usuario, 1,
                nombre_archivo, descripcion, base_datos
            )
            cur.execute(
                f"INSERT INTO `administracion_respaldos` ({columnas}) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE "
                "`fecha_respaldo`=VALUES(`fecha_respaldo`), "
                "`tamaño_respaldo`=VALUES(`tamaño_respaldo`), "
                "`estado`=VALUES(`estado`), "
                "`nombre_archivo`=VALUES(`nombre_archivo`), "
                "`descripcion`=VALUES(`descripcion`), "
                "`base_datos`=VALUES(`base_datos`)",
                valores,
            )
            conn.commit()
            logger.info(
                '[Respaldo] Metadatos registrados (BD=%s, id=%s).',
                conn.database, id_respaldo,
            )
            return conn.database
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def __limpiar_nombre(nombre):
        return re.sub(r'[^A-Za-z0-9_\-]', '_', nombre.strip())[:100]

    @staticmethod
    def __formatear_tamano(bytes_size):
        for unit in ('B', 'KB', 'MB', 'GB'):
            if bytes_size < 1024:
                return f'{bytes_size:.1f} {unit}'
            bytes_size /= 1024
        return f'{bytes_size:.1f} GB'

    @staticmethod
    def formatear_tamano(bytes_size):
        return RespaldoModel.__formatear_tamano(bytes_size)

    @staticmethod
    def __resolver_ejecutable(variable, nombres, laragon_nombre):
        configurado = os.getenv(variable, '').strip()
        if configurado:
            return configurado

        for nombre in nombres:
            encontrado = shutil.which(nombre)
            if encontrado:
                return encontrado

        if os.name == 'posix':
            candidato = f'/usr/bin/{laragon_nombre}'
            if os.path.isfile(candidato) and os.access(candidato, os.X_OK):
                return candidato

        if os.name == 'nt':
            laragon_root = Path(os.getenv('LARAGON_ROOT', r'C:\laragon'))
            candidatos = list(laragon_root.glob(f'bin/mysql/*/bin/{laragon_nombre}.exe'))
            if candidatos:
                return str(max(candidatos, key=lambda candidato: candidato.stat().st_mtime))
        return nombres[0]

    @staticmethod
    def __obtener_config_bd(base_datos='principal'):
        base_datos = RespaldoModel.__validar_base_datos(base_datos)
        cfg = dict(RespaldoModel.configuracion_db())
        if base_datos == 'seguridad':
            cfg['database'] = os.getenv('DB_NAME_SEGURIDAD', 'invilara_seguridad')
        return {
            'host': cfg['host'],
            'port': cfg.get('port', int(os.getenv('DB_PORT', '3306'))),
            'user': cfg['user'],
            'password': cfg.get('password', ''),
            'database': cfg['database'],
            'charset': cfg.get('charset', 'utf8mb4'),
            'mysqldump': RespaldoModel.__resolver_ejecutable(
                'MYSQLDUMP_PATH', ('mysqldump', 'mariadb-dump'), 'mysqldump'
            ),
            'mysql': RespaldoModel.__resolver_ejecutable(
                'MYSQL_PATH', ('mysql', 'mariadb'), 'mysql'
            ),
        }

    @staticmethod
    def __es_cliente_mariadb(ejecutable):
        if 'mariadb' in Path(ejecutable).name.lower():
            return True
        resultado = subprocess.run(
            [ejecutable, '--version'], stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if resultado.returncode != 0:
            detalle = resultado.stderr
            if isinstance(detalle, bytes):
                detalle = detalle.decode('utf-8', errors='replace')
            raise RuntimeError(detalle or 'No se pudo identificar el cliente mysqldump.')
        version = resultado.stdout
        if isinstance(version, bytes):
            version = version.decode('utf-8', errors='replace')
        return 'mariadb' in version.lower()

    def __exportar_dump(self, ruta_salida, base_datos='principal'):
        base_datos = self.__validar_base_datos(base_datos)
        cfg = self.__obtener_config_bd(base_datos)
        comando = [
            cfg['mysqldump'],
            f"--host={cfg['host']}",
            f"--port={cfg.get('port', 3306)}",
            f"--user={cfg['user']}",
            f"--default-character-set={cfg['charset']}",
            '--routines',
            '--triggers',
            '--events',
            '--single-transaction',
            '--add-drop-table',
            '--skip-lock-tables',
            '--hex-blob',
        ]
        if not self.__es_cliente_mariadb(cfg['mysqldump']):
            comando.append('--set-gtid-purged=OFF')
        comando.extend(('--databases', cfg['database']))
        if cfg['password']:
            comando.insert(3, f"--password={cfg['password']}")
        with open(ruta_salida, 'wb') as archivo:
            resultado = subprocess.run(comando, stdout=archivo, stderr=subprocess.PIPE)
        if resultado.returncode != 0:
            detalle = resultado.stderr
            if isinstance(detalle, bytes):
                detalle = detalle.decode('utf-8', errors='replace')
            raise RuntimeError(detalle or 'Error al ejecutar mysqldump/mariadb-dump.')
        return os.path.exists(ruta_salida) and os.path.getsize(ruta_salida) > 0

    @staticmethod
    def __retargetear_declaracion_bd(linea, nombre_bd):
        identificador = '`' + nombre_bd.replace('`', '``') + '`'
        patron_create = re.compile(
            r'^(\s*CREATE\s+DATABASE\s+)(?:(?:/\*!\d*\s*)?IF\s+NOT\s+EXISTS(?:\*/)?\s*)?'
            r'(`(?:``|[^`])+`|[A-Za-z0-9_$.-]+)(.*)$',
            re.IGNORECASE,
        )
        patron_use = re.compile(
            r'^(\s*USE\s+)(`(?:``|[^`])+`|[A-Za-z0-9_$.-]+)(\s*;)',
            re.IGNORECASE,
        )
        linea = patron_create.sub(
            lambda match: match.group(1) + 'IF NOT EXISTS ' + identificador + match.group(3),
            linea,
            count=1,
        )
        return patron_use.sub(
            lambda match: match.group(1) + identificador + match.group(3), linea, count=1
        )

    @staticmethod
    def __es_declaracion_gtid(linea):
        return re.match(
            r'^\s*SET\s+@@GLOBAL\.GTID_PURGED\s*=',
            linea,
            re.IGNORECASE,
        ) is not None

    def __importar_sql(self, ruta_archivo, base_datos='principal'):
        base_datos = self.__validar_base_datos(base_datos)
        cfg = self.__obtener_config_bd(base_datos)
        comando = [
            cfg['mysql'],
            f"--host={cfg['host']}",
            f"--port={cfg.get('port', 3306)}",
            f"--user={cfg['user']}",
            f"--default-character-set={cfg['charset']}",
            '--binary-mode',
            '--auto-rehash',
            cfg['database'],
        ]
        if cfg['password']:
            comando.insert(3, f"--password={cfg['password']}")

        os.makedirs(self.__carpeta_respaldos, exist_ok=True)
        descriptor, ruta_temporal = tempfile.mkstemp(
            prefix='respaldo_importacion_', suffix='.sql', dir=self.__carpeta_respaldos
        )
        try:
            with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as salida:
                with open(ruta_archivo, 'r', encoding='utf-8-sig', newline='') as entrada:
                    for linea in entrada:
                        if self.__es_declaracion_gtid(linea):
                            continue
                        salida.write(
                            self.__retargetear_declaracion_bd(linea, cfg['database'])
                        )
            with open(ruta_temporal, 'rb') as entrada:
                resultado = subprocess.run(
                    comando, stdin=entrada, stdout=subprocess.PIPE, stderr=subprocess.PIPE
                )
            if resultado.returncode != 0:
                detalle = resultado.stderr
                if isinstance(detalle, bytes):
                    detalle = detalle.decode('utf-8', errors='replace')
                raise RuntimeError(detalle or 'Error al ejecutar la importación mysql/mariadb.')
            return True
        except UnicodeError as error:
            raise RuntimeError('El archivo SQL debe estar codificado en UTF-8.') from error
        except FileNotFoundError as error:
            raise RuntimeError(
                'No se encontró el cliente mysql o mariadb. Configure MYSQL_PATH si es necesario.'
            ) from error
        finally:
            try:
                os.remove(ruta_temporal)
            except OSError:
                logger.warning('No se pudo eliminar el SQL temporal de importación: %s', ruta_temporal)

    def __registrar_archivo(self, ruta_archivo, descripcion, id_usuario, base_datos):
        if not self.__asegurar_tabla_seguridad():
            raise RuntimeError('No se pudo preparar el catálogo de respaldos en Seguridad.')
        siguiente_id = self.__siguiente_id()
        self.__guardar_en_seguridad(
            siguiente_id, os.path.basename(ruta_archivo),
            os.path.getsize(ruta_archivo), descripcion, id_usuario, base_datos,
        )
        return siguiente_id

    def __crear_respaldo(
        self, descripcion='', id_usuario=None, nombre_archivo='', base_datos='principal'
    ):
        base_datos = self.__validar_base_datos(base_datos, permitir_ambas=True)
        os.makedirs(self.__carpeta_respaldos, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        extension = '.zip' if base_datos == 'ambas' else '.sql'
        prefijo = 'respaldo_completo' if base_datos == 'ambas' else f'respaldo_{base_datos}'
        nombre_sin_extension = os.path.splitext(str(nombre_archivo or '').strip())[0]
        if nombre_sin_extension:
            nombre_archivo = self.__limpiar_nombre(nombre_sin_extension) + extension
        else:
            nombre_archivo = f'{prefijo}_{timestamp}{extension}'
        ruta_salida = os.path.join(self.__carpeta_respaldos, nombre_archivo)
        descripcion = re.sub(r'[<\'";\\]', '', descripcion).strip()[:255]

        try:
            if base_datos == 'ambas':
                with tempfile.TemporaryDirectory(
                    prefix='respaldo_completo_', dir=self.__carpeta_respaldos
                ) as carpeta_temporal:
                    with zipfile.ZipFile(
                        ruta_salida, 'w', compression=zipfile.ZIP_DEFLATED
                    ) as paquete:
                        nombres_bd = set()
                        for destino in self.BASES_DATOS:
                            config = self.__obtener_config_bd(destino)
                            if config['database'] in nombres_bd:
                                raise RuntimeError(
                                    'Los nombres configurados para las bases de datos deben ser distintos.'
                                )
                            nombres_bd.add(config['database'])
                            nombre_sql = f'{destino}.sql'
                            ruta_sql = os.path.join(carpeta_temporal, nombre_sql)
                            if not self.__exportar_dump(ruta_sql, destino):
                                raise RuntimeError(f'No se generó el respaldo de {destino}.')
                            paquete.write(ruta_sql, arcname=nombre_sql)
            elif not self.__exportar_dump(ruta_salida, base_datos):
                raise RuntimeError('No se pudo generar el archivo SQL de respaldo.')
        except FileNotFoundError as error:
            if os.path.exists(ruta_salida):
                try:
                    os.remove(ruta_salida)
                except OSError:
                    logger.exception('No se pudo limpiar el respaldo incompleto sin cliente MySQL.')
            raise RuntimeError(
                'mysqldump no está disponible; instale el cliente MySQL/MariaDB o configure MYSQLDUMP_PATH.'
            ) from error
        except Exception as error:
            if os.path.exists(ruta_salida):
                try:
                    os.remove(ruta_salida)
                except OSError:
                    logger.exception('No se pudo limpiar un archivo de respaldo incompleto.')
            raise RuntimeError(f'Error al generar respaldo: {error}') from error

        if not self.__asegurar_tabla_seguridad():
            raise RuntimeError('No se pudo preparar la tabla de respaldos en Seguridad.')
        try:
            siguiente_id = self.__siguiente_id()
        except Exception as error:
            raise RuntimeError(f'Error al obtener el siguiente ID de respaldo: {error}') from error
        try:
            self.__guardar_en_seguridad(
                siguiente_id, nombre_archivo, os.path.getsize(ruta_salida),
                descripcion, id_usuario, base_datos,
            )
        except Exception as error:
            logger.exception('No se pudo registrar el respaldo en la BD de seguridad.')
            raise RuntimeError(
                f'Error al registrar respaldo en Seguridad: {error}'
            ) from error
        return {
            'id_respaldo': siguiente_id,
            'nombre_archivo': nombre_archivo,
            'fecha_respaldo': datetime.now(),
            'tamano': os.path.getsize(ruta_salida),
            'descripcion': descripcion,
            'base_datos': base_datos,
            'estado': 1,
        }

    @staticmethod
    def __normalizar_fila(fila):
        tamano_mb = fila.get('tamaño_respaldo') or 0
        try:
            tamano_bytes = int(round(float(tamano_mb) * 1024 * 1024))
        except (TypeError, ValueError):
            tamano_bytes = 0
        fila['tamano'] = tamano_bytes
        fila['tamano_formateado'] = RespaldoModel.formatear_tamano(tamano_bytes)
        fila['nombre_archivo'] = fila.get('nombre_archivo') or ''
        fila['descripcion'] = fila.get('descripcion') or ''
        fila['base_datos'] = fila.get('base_datos') or 'principal'
        return fila

    def __listar_respaldos(self):
        self.__asegurar_tabla_seguridad()
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT * FROM `administracion_respaldos` "
                "WHERE `estado`=1 ORDER BY `fecha_respaldo` DESC"
            )
            return [self.__normalizar_fila(dict(fila)) for fila in (cur.fetchall() or [])]
        except Exception:
            logger.exception('Error al listar respaldos.')
            return []
        finally:
            cur.close()
            conn.close()

    def __obtener_por_id(self, id_respaldo):
        self.__asegurar_tabla_seguridad()
        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            return None
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT * FROM `administracion_respaldos` "
                "WHERE `id_respaldo`=%s AND `estado`=1",
                (id_respaldo,),
            )
            fila = cur.fetchone()
            return self.__normalizar_fila(dict(fila)) if fila else None
        except Exception:
            logger.exception('Error al obtener el respaldo %s.', id_respaldo)
            return None
        finally:
            cur.close()
            conn.close()

    def __eliminar_respaldo(self, id_respaldo):
        respaldo = self.__obtener_por_id(id_respaldo)
        if not respaldo:
            return False
        ruta = os.path.join(self.__carpeta_respaldos, respaldo['nombre_archivo'])
        try:
            if respaldo['nombre_archivo'] and os.path.exists(ruta):
                os.remove(ruta)
        except OSError:
            logger.exception('No se pudo eliminar el archivo de respaldo %s.', ruta)
            return False

        conn = self.obtener_conexion_seguridad_segura()
        if not conn:
            return False
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE `administracion_respaldos` SET `estado`=0 "
                "WHERE `id_respaldo`=%s AND `estado`=1",
                (id_respaldo,),
            )
            conn.commit()
            return cur.rowcount > 0
        except Exception:
            logger.exception('No se pudo marcar como eliminado el respaldo %s.', id_respaldo)
            return False
        finally:
            cur.close()
            conn.close()

    def __extraer_paquete(self, ruta_archivo):
        config_por_base = {
            base: self.__obtener_config_bd(base) for base in self.BASES_DATOS
        }
        nombres_configurados = {
            config['database'] for config in config_por_base.values()
        }
        if len(nombres_configurados) != 2:
            raise ValueError('Los nombres configurados para las bases de datos deben ser distintos.')
        nombres_esperados = {
            f'{base}.sql': base for base in self.BASES_DATOS
        }

        carpeta_temporal = tempfile.TemporaryDirectory(
            prefix='importar_respaldo_', dir=self.__carpeta_respaldos
        )
        rutas_sql = {}
        try:
            with zipfile.ZipFile(ruta_archivo, 'r') as paquete:
                miembros = [miembro for miembro in paquete.infolist() if not miembro.is_dir()]
                nombres = [miembro.filename for miembro in miembros]
                if len(nombres) != 2 or set(nombres) != set(nombres_esperados):
                    raise ValueError(
                        'El ZIP debe contener exactamente los respaldos SQL de las bases principal y seguridad.'
                    )
                for miembro in miembros:
                    if miembro.file_size == 0:
                        raise ValueError(f'El archivo {miembro.filename} está vacío.')
                    destino = nombres_esperados[miembro.filename]
                    ruta_sql = os.path.join(carpeta_temporal.name, f'{destino}.sql')
                    with paquete.open(miembro, 'r') as entrada, open(ruta_sql, 'wb') as salida:
                        shutil.copyfileobj(entrada, salida)
                    rutas_sql[destino] = ruta_sql
            return carpeta_temporal, rutas_sql
        except Exception:
            carpeta_temporal.cleanup()
            raise

    def __importar_objetivos(self, rutas_sql, objetivos):
        respaldos_previos = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        for destino in objetivos:
            ruta_previa = os.path.join(
                self.__carpeta_respaldos,
                f'pre_restauracion_{destino}_{timestamp}.sql',
            )
            try:
                if not self.__exportar_dump(ruta_previa, destino):
                    raise RuntimeError('El archivo preventivo quedó vacío.')
            except Exception as error:
                raise RuntimeError(
                    f'No se inició la restauración: falló el respaldo preventivo de {destino}: {error}'
                ) from error
            respaldos_previos[destino] = ruta_previa

        try:
            for destino in objetivos:
                self.__importar_sql(rutas_sql[destino], destino)
            if 'seguridad' in objetivos and not self.__asegurar_tabla_seguridad():
                raise RuntimeError(
                    'No se pudo comprobar el esquema de administración de respaldos tras restaurar Seguridad.'
                )
        except Exception as error:
            errores_reversion = []
            for destino in reversed(objetivos):
                try:
                    self.__importar_sql(respaldos_previos[destino], destino)
                except Exception as error_reversion:
                    errores_reversion.append(f'{destino}: {error_reversion}')
            rutas = ', '.join(respaldos_previos.values())
            if errores_reversion:
                raise RuntimeError(
                    f'Falló la importación ({error}) y la restauración automática también falló '
                    f'({"; ".join(errores_reversion)}). Respaldos preventivos conservados: {rutas}'
                ) from error
            raise RuntimeError(
                f'Falló la importación y se restauraron los datos anteriores. '
                f'Respaldos preventivos conservados: {rutas}. Detalle: {error}'
            ) from error
        return respaldos_previos

    def __importar_respaldo(
        self, ruta_archivo, descripcion='', id_usuario=None, base_datos='principal'
    ):
        base_datos = self.__validar_base_datos(base_datos, permitir_ambas=True)
        extension = os.path.splitext(ruta_archivo)[1].lower()
        if extension not in ('.sql', '.zip'):
            raise ValueError('El archivo debe ser un respaldo .sql o .zip.')
        if not os.path.isfile(ruta_archivo) or os.path.getsize(ruta_archivo) == 0:
            raise ValueError('El archivo de respaldo está vacío o no existe.')

        carpeta_temporal = None
        try:
            if extension == '.zip':
                if base_datos != 'ambas':
                    raise ValueError('Seleccione "Ambas bases" para restaurar un paquete ZIP completo.')
                carpeta_temporal, rutas_sql = self.__extraer_paquete(ruta_archivo)
                objetivos = list(self.BASES_DATOS)
            else:
                if base_datos == 'ambas':
                    raise ValueError('Un archivo .sql solo puede restaurar una base de datos.')
                rutas_sql = {base_datos: ruta_archivo}
                objetivos = [base_datos]
            respaldos_previos = self.__importar_objetivos(rutas_sql, objetivos)
        except Exception as error:
            raise RuntimeError(f'Error al importar respaldo: {error}') from error
        finally:
            if carpeta_temporal:
                carpeta_temporal.cleanup()

        descripcion = re.sub(
            r'[<\'";\\]', '', descripcion
        ).strip()[:255] or 'Respaldo importado'
        ids_respaldos = []
        advertencia = None
        try:
            for destino, ruta_previa in respaldos_previos.items():
                ids_respaldos.append(self.__registrar_archivo(
                    ruta_previa,
                    f'Respaldo preventivo antes de restaurar {base_datos}',
                    id_usuario,
                    destino,
                ))
            ids_respaldos.append(self.__registrar_archivo(
                ruta_archivo, descripcion, id_usuario, base_datos
            ))
        except Exception as error:
            advertencia = (
                'La restauración terminó, pero no se pudieron registrar todos los respaldos '
                f'en Seguridad: {error}'
            )
            logger.exception('No se pudo registrar la importación en la BD de seguridad.')

        return {
            'id_respaldo': ids_respaldos[-1] if ids_respaldos else None,
            'advertencia': advertencia,
            'db_seguridad': os.getenv('DB_NAME_SEGURIDAD', 'invilara_seguridad'),
            'base_datos': base_datos,
            'respaldos_previos': [
                os.path.basename(ruta) for ruta in respaldos_previos.values()
            ],
        }

    def crear_respaldo(
        self, descripcion='', id_usuario=None, nombre_archivo='', base_datos='principal'
    ):
        return self.__crear_respaldo(descripcion, id_usuario, nombre_archivo, base_datos)

    def listar_respaldos(self):
        return self.__listar_respaldos()

    def obtener_por_id(self, id_respaldo):
        return self.__obtener_por_id(id_respaldo)

    def eliminar_respaldo(self, id_respaldo):
        return self.__eliminar_respaldo(id_respaldo)

    def importar_respaldo(
        self, ruta_archivo, descripcion='', id_usuario=None, base_datos='principal'
    ):
        return self.__importar_respaldo(
            ruta_archivo, descripcion, id_usuario, base_datos
        )
