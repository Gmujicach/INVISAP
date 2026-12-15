from decimal import Decimal
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import zipfile

import pytest

from models.model_respaldo import RespaldoModel


def test_limpia_nombre_de_archivo_de_respaldo():
    assert RespaldoModel._RespaldoModel__limpiar_nombre('copia de bd!.sql') == 'copia_de_bd__sql'


def test_formatea_tamano_de_respaldo():
    assert RespaldoModel._RespaldoModel__formatear_tamano(1024) == '1.0 KB'
    assert RespaldoModel._RespaldoModel__formatear_tamano(1048576) == '1.0 MB'


def _db(cursor=None, database='invilara_seguridad'):
    cursor = cursor or MagicMock()
    connection = MagicMock()
    connection.cursor.return_value = cursor
    connection.database = database
    return connection, cursor


def _model_without_constructor():
    return RespaldoModel.__new__(RespaldoModel)


def test_constructor_crea_la_carpeta_si_no_existe():
    with patch.object(RespaldoModel, 'CARPETA_RESPALDOS', 'respaldos-test'), \
            patch.object(RespaldoModel, '_RespaldoModel__asegurar_tabla_seguridad', return_value=False), \
            patch('models.model_respaldo.os.path.exists', return_value=False), \
            patch('models.model_respaldo.os.makedirs') as makedirs:
        RespaldoModel()

    makedirs.assert_called_once_with('respaldos-test', exist_ok=True)


def test_asegurar_tabla_agrega_columnas_faltantes_y_ensancha_decimal():
    connection, cursor = _db()
    cursor.fetchone.side_effect = [None, None, None, (None, 'decimal(4,2)')]
    model = _model_without_constructor()

    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__asegurar_tabla_seguridad() is True

    executed = [item.args[0] for item in cursor.execute.call_args_list]
    assert any('ADD COLUMN `nombre_archivo`' in sql for sql in executed)
    assert any('ADD COLUMN `descripcion`' in sql for sql in executed)
    assert any('ADD COLUMN `base_datos`' in sql for sql in executed)
    assert any('MODIFY `tamaño_respaldo` decimal(10,2)' in sql for sql in executed)
    connection.commit.assert_called_once_with()
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_asegurar_tabla_no_conecta_y_cierra_en_error():
    model = _model_without_constructor()
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=None):
        assert model._RespaldoModel__asegurar_tabla_seguridad() is False

    connection, cursor = _db()
    cursor.execute.side_effect = RuntimeError('DDL rechazado')
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__asegurar_tabla_seguridad() is False
    connection.commit.assert_not_called()
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_asegurar_tabla_no_modifica_columnas_ya_migradas():
    connection, cursor = _db()
    cursor.fetchone.side_effect = [
        ('nombre_archivo', 'varchar(255)'),
        ('descripcion', 'varchar(255)'),
        ('base_datos', 'varchar(32)'),
        ('tamaño_respaldo', 'decimal(10,2)'),
    ]
    model = _model_without_constructor()
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__asegurar_tabla_seguridad() is True

    sql_statements = [item.args[0] for item in cursor.execute.call_args_list]
    assert not any(sql.startswith('ALTER TABLE') for sql in sql_statements)
    connection.commit.assert_called_once_with()


def test_siguiente_id_usa_maximo_y_cierra_recursos():
    connection, cursor = _db()
    cursor.fetchone.return_value = (17,)
    model = _model_without_constructor()
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__siguiente_id() == 17

    assert 'MAX(`id_respaldo`)' in cursor.execute.call_args.args[0]
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_siguiente_id_falla_sin_conexion_y_usa_uno_si_no_hay_fila():
    model = _model_without_constructor()
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=None):
        with pytest.raises(RuntimeError, match='No se pudo conectar'):
            model._RespaldoModel__siguiente_id()

    connection, cursor = _db()
    cursor.fetchone.return_value = None
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__siguiente_id() == 1


def test_guardar_en_seguridad_inserta_datos_normalizados_y_confirma():
    connection, cursor = _db()
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad') as asegurar, \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model._RespaldoModel__guardar_en_seguridad(4, 'bd.sql', 1_572_864, 'diario', None) == 'invilara_seguridad'

    asegurar.assert_called_once_with()
    sql, values = cursor.execute.call_args.args
    assert 'ON DUPLICATE KEY UPDATE' in sql
    assert values[0] == 4
    assert values[2:4] == (Decimal('1.5'), 1)
    assert values[5:] == ('bd.sql', 'diario', 'principal')
    connection.commit.assert_called_once_with()
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_guardar_en_seguridad_limita_tamano_y_falla_sin_conexion():
    model = _model_without_constructor()
    with patch.object(model, 'obtener_conexion_seguridad_segura', return_value=None):
        with pytest.raises(RuntimeError, match='No se pudo conectar'):
            model._RespaldoModel__guardar_en_seguridad(1, 'x.sql', 0, '', 3)


def test_guardar_en_seguridad_satura_tamano_y_preserva_usuario():
    connection, cursor = _db()
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        model._RespaldoModel__guardar_en_seguridad(2, 'grande.sql', 10**18, 'larga', 15)

    values = cursor.execute.call_args.args[1]
    assert values[2] == Decimal('99999999.99')
    assert values[3] == 15
    connection.commit.assert_called_once_with()


def test_limpia_nombre_y_formatea_limites_y_tamanos_muy_grandes():
    assert RespaldoModel._RespaldoModel__limpiar_nombre('! / db..sql') == '____db__sql'
    assert RespaldoModel._RespaldoModel__formatear_tamano(0) == '0.0 B'
    assert RespaldoModel._RespaldoModel__formatear_tamano(1023) == '1023.0 B'
    assert RespaldoModel._RespaldoModel__formatear_tamano(1024 ** 3) == '1.0 GB'
    assert RespaldoModel._RespaldoModel__formatear_tamano(1024 ** 4) == '1.0 GB'


def test_obtener_config_bd_devuelve_config_y_comandos_por_defecto():
    config = {'host': 'db.local', 'user': 'tester', 'password': '', 'database': 'app', 'charset': 'utf8mb4'}
    with patch.object(RespaldoModel, 'configuracion_db', return_value=config), \
            patch('models.model_respaldo.shutil.which', return_value=None), \
            patch('models.model_respaldo.os.name', 'posix'):
        result = RespaldoModel._RespaldoModel__obtener_config_bd()

    assert result == {**config, 'port': 3306, 'mysqldump': 'mysqldump', 'mysql': 'mysql'}


def test_resolver_ejecutable_usa_ruta_usr_bin_en_linux_si_no_esta_en_path():
    def existe_en_usr_bin(ruta):
        return ruta in ('/usr/bin/mysqldump', '/usr/bin/mysql')

    with patch('models.model_respaldo.shutil.which', return_value=None), \
            patch('models.model_respaldo.os.name', 'posix'), \
            patch('models.model_respaldo.os.path.isfile', side_effect=existe_en_usr_bin), \
            patch('models.model_respaldo.os.access', return_value=True):
        mysqldump = RespaldoModel._RespaldoModel__resolver_ejecutable(
            'MYSQLDUMP_PATH', ('mysqldump', 'mariadb-dump'), 'mysqldump'
        )
        mysql = RespaldoModel._RespaldoModel__resolver_ejecutable(
            'MYSQL_PATH', ('mysql', 'mariadb'), 'mysql'
        )

    assert mysqldump == '/usr/bin/mysqldump'
    assert mysql == '/usr/bin/mysql'


def test_exportar_dump_y_importar_sql_invocan_clientes_y_reportan_fallos():
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = tempfile.gettempdir()
    config = {'mysqldump': 'dump', 'mysql': 'mysql', 'host': 'h', 'user': 'u',
              'password': '', 'charset': 'utf8mb4', 'database': 'db'}
    output = MagicMock()
    output.__enter__.return_value = output
    output.__exit__.return_value = False
    version = SimpleNamespace(returncode=0, stdout=b'mysqldump MySQL', stderr=b'')
    result = SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('builtins.open', return_value=output), \
            patch('models.model_respaldo.subprocess.run', side_effect=[version, result, result]) as run, \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=5):
        assert model._RespaldoModel__exportar_dump('out.sql') is True
        assert model._RespaldoModel__importar_sql('in.sql') is True

    export_command = run.call_args_list[1].args[0]
    import_command = run.call_args_list[2].args[0]
    assert export_command[0] == 'dump' and '--single-transaction' in export_command
    assert '--databases' in export_command
    assert '--set-gtid-purged=OFF' in export_command
    assert import_command[0] == 'mysql' and '--binary-mode' in import_command
    assert run.call_args_list[1].kwargs['stdout'] is output
    assert run.call_args_list[2].kwargs['stdin'] is output

    failed = SimpleNamespace(returncode=2, stdout=b'', stderr=b'client failed')
    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('builtins.open', return_value=output), \
            patch('models.model_respaldo.subprocess.run', side_effect=[version, failed, failed]), \
            patch('models.model_respaldo.os.path.exists', return_value=False), \
            patch('models.model_respaldo.os.path.getsize', return_value=0):
        with pytest.raises(RuntimeError, match='client failed'):
            model._RespaldoModel__exportar_dump('out.sql')
        with pytest.raises(RuntimeError, match='client failed'):
            model._RespaldoModel__importar_sql('in.sql')


def test_clientes_mysql_incluyen_password_y_exportacion_parcial_es_valida():
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = tempfile.gettempdir()
    config = {'mysqldump': 'dump', 'mysql': 'mysql', 'host': 'h', 'user': 'u',
              'password': 'secret-test', 'charset': 'utf8mb4', 'database': 'db'}
    output = MagicMock()
    output.__enter__.return_value = output
    output.__exit__.return_value = False
    version = SimpleNamespace(returncode=0, stdout=b'mysqldump MySQL', stderr=b'')
    partial_result = SimpleNamespace(returncode=1, stdout=b'', stderr=b'warning')
    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('builtins.open', return_value=output), \
            patch('models.model_respaldo.subprocess.run', side_effect=[version, partial_result]) as run, \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=1):
        with pytest.raises(RuntimeError, match='warning'):
            model._RespaldoModel__exportar_dump('out.sql')
    assert '--password=secret-test' in run.call_args_list[1].args[0]

    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('builtins.open', return_value=output), \
            patch('models.model_respaldo.subprocess.run', return_value=SimpleNamespace(returncode=0, stdout=b'', stderr=b'')) as run:
        assert model._RespaldoModel__importar_sql('in.sql') is True
    assert '--password=secret-test' in run.call_args.args[0]


def test_exportar_con_mariadb_no_usa_opcion_gtid_especifica_de_mysql():
    model = _model_without_constructor()
    config = {
        'mysqldump': 'mariadb-dump', 'mysql': 'mariadb', 'host': 'h', 'port': 3306,
        'user': 'u', 'password': '', 'charset': 'utf8mb4', 'database': 'db',
    }
    output = MagicMock()
    output.__enter__.return_value = output
    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('builtins.open', return_value=output), \
            patch('models.model_respaldo.subprocess.run', return_value=SimpleNamespace(
                returncode=0, stdout=b'', stderr=b''
            )) as run, \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=10):
        assert model._RespaldoModel__exportar_dump('out.sql') is True

    comando = run.call_args.args[0]
    assert '--databases' in comando
    assert '--set-gtid-purged=OFF' not in comando


def test_crear_respaldo_limpia_datos_y_devuelve_metadatos():
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=20), \
            patch.object(model, '_RespaldoModel__exportar_dump', return_value=True) as export, \
            patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad') as asegurar, \
            patch.object(model, '_RespaldoModel__siguiente_id', return_value=9), \
            patch.object(model, '_RespaldoModel__guardar_en_seguridad') as guardar:
        result = model.crear_respaldo('  <diario>; "ok"  ', 6, 'respaldo final')

    assert result['id_respaldo'] == 9
    assert result['nombre_archivo'] == 'respaldo_final.sql'
    assert result['descripcion'] == 'diario> ok'
    assert result['tamano'] == 20
    export.assert_called_once_with('respaldos\\respaldo_final.sql', 'principal')
    asegurar.assert_called_once_with()
    guardar.assert_called_once_with(9, 'respaldo_final.sql', 20, 'diario> ok', 6, 'principal')


def test_crear_respaldo_envuelve_errores_de_exportacion_y_registro():
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch.object(model, '_RespaldoModel__exportar_dump', side_effect=FileNotFoundError()):
        with pytest.raises(RuntimeError, match='mysqldump no está disponible'):
            model.crear_respaldo()

    with patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=10), \
            patch.object(model, '_RespaldoModel__exportar_dump', return_value=True), \
            patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, '_RespaldoModel__siguiente_id', return_value=2), \
            patch.object(model, '_RespaldoModel__guardar_en_seguridad', side_effect=ValueError('write')):
        with pytest.raises(RuntimeError, match='Error al registrar respaldo'):
            model.crear_respaldo()


def test_crear_respaldo_genera_nombre_automatico_e_interpreta_errores_de_id():
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch('models.model_respaldo.os.path.getsize', return_value=3), \
            patch.object(model, '_RespaldoModel__exportar_dump', return_value=True) as export, \
            patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, '_RespaldoModel__siguiente_id', side_effect=ValueError('id error')):
        with pytest.raises(RuntimeError, match='Error al obtener el siguiente ID'):
            model.crear_respaldo()

    assert export.call_args.args[0].startswith('respaldos\\respaldo_principal_')
    assert export.call_args.args[0].endswith('.sql')

    with patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=True), \
            patch.object(model, '_RespaldoModel__exportar_dump', return_value=False):
        with pytest.raises(RuntimeError, match='No se pudo generar'):
            model.crear_respaldo()


@pytest.mark.parametrize(
    ('row', 'expected_size', 'formatted'),
    [({'tamaño_respaldo': '2.5'}, 2_621_440, '2.5 MB'),
     ({'tamaño_respaldo': 'invalid'}, 0, '0.0 B'),
     ({'tamaño_respaldo': None}, 0, '0.0 B')],
)
def test_normalizar_fila_convierte_tamano_y_completa_campos(row, expected_size, formatted):
    normalized = RespaldoModel._RespaldoModel__normalizar_fila(row)
    assert normalized['tamano'] == expected_size
    assert normalized['tamano_formateado'] == formatted
    assert normalized['nombre_archivo'] == ''
    assert normalized['descripcion'] == ''


def test_listar_respaldos_normaliza_resultados_y_cierra_conexion():
    connection, cursor = _db()
    cursor.fetchall.return_value = [{'tamaño_respaldo': 1, 'nombre_archivo': 'a.sql'}]
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        result = model.listar_respaldos()

    assert result[0]['tamano'] == 1_048_576
    assert result[0]['nombre_archivo'] == 'a.sql'
    assert cursor.execute.call_args.args[1:] == ()
    assert 'WHERE `estado`=1' in cursor.execute.call_args.args[0]
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_listar_respaldos_conexion_ausente_o_error_devuelve_lista_vacia():
    model = _model_without_constructor()
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=None):
        assert model.listar_respaldos() == []

    connection, cursor = _db()
    cursor.execute.side_effect = RuntimeError('select failed')
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model.listar_respaldos() == []
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_obtener_por_id_normaliza_no_encontrado_y_error():
    model = _model_without_constructor()
    connection, cursor = _db()
    cursor.fetchone.return_value = {'tamaño_respaldo': 1, 'nombre_archivo': 'a.sql'}
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        result = model.obtener_por_id(3)
    assert result['tamano'] == 1_048_576
    assert cursor.execute.call_args.args[1] == (3,)
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()

    cursor.fetchone.return_value = None
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model.obtener_por_id(3) is None


def test_eliminar_respaldo_actualiza_estado_y_cubre_sin_registro_o_db():
    model = _model_without_constructor()
    connection, cursor = _db()
    cursor.rowcount = 1
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, '_RespaldoModel__obtener_por_id', return_value={'nombre_archivo': 'a.sql'}), \
            patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=False), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        assert model.eliminar_respaldo(4) is True

    assert cursor.execute.call_args.args[1] == (4,)
    connection.commit.assert_called_once_with()
    cursor.close.assert_called_once_with()
    connection.close.assert_called_once_with()

    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, '_RespaldoModel__obtener_por_id', return_value=None):
        assert model.eliminar_respaldo(4) is False
    with patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad'), \
            patch.object(model, '_RespaldoModel__obtener_por_id', return_value={'nombre_archivo': 'a.sql'}), \
            patch.object(model, '_RespaldoModel__carpeta_respaldos', 'respaldos', create=True), \
            patch('models.model_respaldo.os.path.exists', return_value=False), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=None):
        assert model.eliminar_respaldo(4) is False


def test_importar_respaldo_registra_con_metadatos_y_devuelve_advertencia_si_falla(tmp_path):
    model = _model_without_constructor()
    archivo = tmp_path / 'copia.sql'
    archivo.write_text('USE `invilara`;\n', encoding='utf-8')
    with patch.object(model, '_RespaldoModel__importar_objetivos', return_value={'principal': 'previa.sql'}) as importar, \
            patch.object(model, '_RespaldoModel__registrar_archivo', side_effect=[6, 7]) as registrar:
        result = model.importar_respaldo(str(archivo), ' <inicial>; ', 2)

    importar.assert_called_once_with({'principal': str(archivo)}, ['principal'])
    assert registrar.call_count == 2
    assert result['id_respaldo'] == 7
    assert result['advertencia'] is None
    assert result['base_datos'] == 'principal'

    with patch.object(model, '_RespaldoModel__importar_objetivos', side_effect=ValueError('invalid SQL')):
        with pytest.raises(RuntimeError, match='Error al importar respaldo'):
            model.importar_respaldo(str(archivo))

    with patch.object(model, '_RespaldoModel__importar_objetivos', return_value={'principal': 'previa.sql'}), \
            patch.object(model, '_RespaldoModel__registrar_archivo', side_effect=RuntimeError('offline')):
        warning = model.importar_respaldo(str(archivo), '', 2)
    assert warning['id_respaldo'] is None
    assert warning['db_seguridad'] == 'invilara_seguridad'
    assert 'no se pudieron registrar' in warning['advertencia']

    with patch.object(model, '_RespaldoModel__importar_objetivos', return_value={'seguridad': 'previa.sql'}), \
            patch.object(model, '_RespaldoModel__registrar_archivo', side_effect=RuntimeError('offline')):
        warning = model.importar_respaldo(str(archivo), '', 2, 'seguridad')
    assert warning['base_datos'] == 'seguridad'


def test_configuracion_de_seguridad_y_clientes_mysql_portables(monkeypatch):
    config = {
        'host': 'db.local', 'user': 'tester', 'password': 'secret',
        'database': 'invilara', 'charset': 'utf8mb4', 'port': 3307,
    }
    monkeypatch.setenv('DB_NAME_SEGURIDAD', 'seguridad_test')
    with patch.object(RespaldoModel, 'configuracion_db', return_value=config), \
            patch('models.model_respaldo.shutil.which', side_effect=lambda command: {
                'mysqldump': None,
                'mariadb-dump': '/usr/bin/mariadb-dump',
                'mysql': None,
                'mariadb': '/usr/bin/mariadb',
            }.get(command)):
        resultado = RespaldoModel._RespaldoModel__obtener_config_bd('seguridad')

    assert resultado['database'] == 'seguridad_test'
    assert resultado['port'] == 3307
    assert resultado['mysqldump'] == '/usr/bin/mariadb-dump'
    assert resultado['mysql'] == '/usr/bin/mariadb'


def test_importar_sql_reapunta_dump_phpmyadmin_a_la_base_seleccionada(tmp_path):
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = str(tmp_path)
    archivo = tmp_path / 'phpmyadmin.sql'
    archivo.write_text(
        'CREATE DATABASE IF NOT EXISTS `origen` DEFAULT CHARACTER SET utf8mb4;\n'
        'CREATE DATABASE /*!32312 IF NOT EXISTS*/ `origen`;\n'
        'USE `origen`;\n'
        "SET @@GLOBAL.GTID_PURGED='uuid:1-1';\n"
        'CREATE TABLE `registro` (`id` int);\n'
        "INSERT INTO `registro` VALUES (1);\n",
        encoding='utf-8',
    )
    config = {
        'mysql': 'mysql', 'host': 'db.local', 'port': 3306, 'user': 'tester',
        'password': '', 'charset': 'utf8mb4', 'database': 'destino_seguridad',
    }
    resultado = SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
    with patch.object(model, '_RespaldoModel__obtener_config_bd', return_value=config), \
            patch('models.model_respaldo.subprocess.run') as ejecutar:
        def leer_dump(comando, stdin, **kwargs):
            sql = stdin.read().decode('utf-8')
            assert 'CREATE DATABASE IF NOT EXISTS `destino_seguridad`' in sql
            assert 'CREATE DATABASE IF NOT EXISTS `destino_seguridad`;' in sql
            assert 'USE `destino_seguridad`;' in sql
            assert '@@GLOBAL.GTID_PURGED' not in sql
            assert 'CREATE TABLE `registro`' in sql
            assert "INSERT INTO `registro` VALUES (1);" in sql
            assert comando[-1] == 'destino_seguridad'
            return resultado
        ejecutar.side_effect = leer_dump
        assert model._RespaldoModel__importar_sql(str(archivo), 'seguridad') is True
    assert ejecutar.call_count == 1


def test_importar_objetivos_respalda_antes_e_restaura_si_falla(tmp_path):
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = str(tmp_path)
    archivo = tmp_path / 'restaurar.sql'
    archivo.write_text('USE `invilara`;\n', encoding='utf-8')
    importaciones = []

    def crear_dump(ruta, base_datos):
        open(ruta, 'wb').write(b'CREATE DATABASE IF NOT EXISTS `db`;\n')
        return True

    def importar(ruta, base_datos):
        importaciones.append((ruta, base_datos))
        if ruta == str(archivo):
            raise RuntimeError('SQL inválido')
        return True

    with patch.object(model, '_RespaldoModel__exportar_dump', side_effect=crear_dump), \
            patch.object(model, '_RespaldoModel__importar_sql', side_effect=importar):
        with pytest.raises(RuntimeError, match='se restauraron los datos anteriores'):
            model._RespaldoModel__importar_objetivos(
                {'principal': str(archivo)}, ['principal']
            )

    assert len(importaciones) == 2
    assert importaciones[0] == (str(archivo), 'principal')
    assert importaciones[1][1] == 'principal'
    assert os.path.isfile(importaciones[1][0])


def test_crear_respaldo_completo_genera_zip_con_los_dos_dumps(tmp_path):
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = str(tmp_path)
    configs = {
        'principal': {'database': 'invilara'},
        'seguridad': {'database': 'invilara_seguridad'},
    }

    def crear_dump(ruta, base_datos):
        open(ruta, 'wb').write(
            f'-- phpMyAdmin SQL Dump\nUSE `{configs[base_datos]["database"]}`;\n'.encode()
        )
        return True

    with patch.object(model, '_RespaldoModel__obtener_config_bd', side_effect=lambda base: configs[base]), \
            patch.object(model, '_RespaldoModel__exportar_dump', side_effect=crear_dump), \
            patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad', return_value=True), \
            patch.object(model, '_RespaldoModel__siguiente_id', return_value=11), \
            patch.object(model, '_RespaldoModel__guardar_en_seguridad') as guardar:
        resultado = model.crear_respaldo(
            'completo', 4, base_datos='ambas'
        )

    assert resultado['base_datos'] == 'ambas'
    assert resultado['nombre_archivo'].endswith('.zip')
    with zipfile.ZipFile(tmp_path / resultado['nombre_archivo']) as paquete:
        assert set(paquete.namelist()) == {'principal.sql', 'seguridad.sql'}
        assert all('-- phpMyAdmin SQL Dump' in paquete.read(nombre).decode() for nombre in paquete.namelist())
    assert guardar.call_args.args[-1] == 'ambas'


def test_restaurar_paquete_zip_respalda_y_aplica_ambas_bases(tmp_path):
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = str(tmp_path)
    paquete_path = tmp_path / 'completo.zip'
    with zipfile.ZipFile(paquete_path, 'w') as paquete:
        paquete.writestr('principal.sql', 'USE `invilara`;\n')
        paquete.writestr('seguridad.sql', 'USE `invilara_seguridad`;\n')
    configs = {
        'principal': {'database': 'invilara'},
        'seguridad': {'database': 'invilara_seguridad'},
    }
    importaciones = []

    def crear_dump(ruta, base_datos):
        open(ruta, 'wb').write(b'-- copia preventiva\n')
        return True

    def importar(ruta, base_datos):
        importaciones.append(base_datos)
        return True

    with patch.object(model, '_RespaldoModel__obtener_config_bd', side_effect=lambda base: configs[base]), \
            patch.object(model, '_RespaldoModel__exportar_dump', side_effect=crear_dump), \
            patch.object(model, '_RespaldoModel__importar_sql', side_effect=importar), \
            patch.object(model, '_RespaldoModel__asegurar_tabla_seguridad', return_value=True), \
            patch.object(model, '_RespaldoModel__registrar_archivo', side_effect=[1, 2, 3]):
        resultado = model.importar_respaldo(
            str(paquete_path), 'paquete', 7, 'ambas'
        )

    assert importaciones == ['principal', 'seguridad']
    assert resultado['base_datos'] == 'ambas'
    assert len(resultado['respaldos_previos']) == 2


def test_migrar_respaldos_anteriores_fuera_de_static_conserva_el_archivo(tmp_path):
    antigua = tmp_path / 'static' / 'respaldos_bd'
    nueva = tmp_path / 'instance' / 'respaldos_bd'
    antigua.mkdir(parents=True)
    nueva.mkdir(parents=True)
    (antigua / 'copia.sql').write_bytes(b'backup')
    connection, cursor = _db()
    cursor.fetchall.return_value = [('copia.sql',)]
    model = _model_without_constructor()
    model._RespaldoModel__carpeta_respaldos = str(nueva)

    with patch.object(RespaldoModel, 'CARPETA_RESPALDOS_ANTERIOR', str(antigua)), \
            patch.object(model, 'obtener_conexion_seguridad_segura', return_value=connection):
        model._RespaldoModel__migrar_respaldos_anteriores()

    assert (nueva / 'copia.sql').read_bytes() == b'backup'
    assert not (antigua / 'copia.sql').exists()
