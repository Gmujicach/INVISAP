import re

import pytest

from controllers import controller_reportesEstadistico


def test_api_reportes_estadisticos_aplica_filtros_y_agrupacion(
    client,
    api_client,
    monkeypatch,
):
    assert client.get('/reporte-estadistico/data').status_code == 401
    llamadas = []

    def obtener_stats(tipo_reporte, filtros, agrupacion):
        llamadas.append((tipo_reporte, filtros, agrupacion))
        return {'solicitudes': [{'label': 'Abiertas', 'valor': 2}]}

    monkeypatch.setattr(
        controller_reportesEstadistico,
        '_obtener_stats_por_tipo',
        obtener_stats,
    )
    respuesta = api_client.get(
        '/reporte-estadistico/data?tipo_reporte=solicitudes&agrupacion=mes&cedula=12345'
    )

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {
        'solicitudes': [{'label': 'Abiertas', 'valor': 2}],
    }
    assert llamadas == [('solicitudes', {'cedula': '12345'}, 'mes')]


@pytest.mark.parametrize(
    ('query', 'mensaje'),
    [
        ('tipo_reporte=modulo-invalido', 'Tipo de reporte estadístico inválido.'),
        ('tipo_reporte=solicitudes&agrupacion=anual', 'Agrupación temporal inválida.'),
    ],
)
def test_api_rechaza_opciones_de_reporte_invalidas(api_client, query, mensaje):
    respuesta = api_client.get('/reporte-estadistico/data?' + query)

    assert respuesta.status_code == 400
    assert respuesta.get_json()['error'] == mensaje


def test_api_reporte_general_devuelve_conteos_por_modulo(api_client, monkeypatch):
    llamadas = []

    def obtener_resumen(tipo_reporte):
        llamadas.append(tipo_reporte)
        return [
            {'modulo': 'Solicitudes', 'total': 4, 'tablas': []},
            {'modulo': 'Usuarios', 'total': 2, 'tablas': []},
        ]

    monkeypatch.setattr(
        controller_reportesEstadistico.modelo_estadistico,
        'obtener_resumen_modulo',
        obtener_resumen,
    )
    respuesta = api_client.get('/reporte-estadistico/data?tipo_reporte=general')

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {
        'por_modulo': [
            {'label': 'Solicitudes', 'valor': 4},
            {'label': 'Usuarios', 'valor': 2},
        ],
    }
    assert llamadas == ['general']


def test_vista_reporte_estadistico_muestra_todos_los_modulos(api_client):
    respuesta = api_client.get('/reportes/reporte-estadistico')
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert 'id="estadoGeneracionPDF"' in contenido
    assert 'id="contenedorProgresoPDF"' in contenido
    assert 'leerPDFConProgreso' in contenido
    assert 'Generando PDF...' in contenido
    assert 'validarOpcionesReporte' in contenido
    assert 'reportValidity()' in contenido
    for valor in (
        'general', 'solicitudes', 'gravedad_obra', 'prioridad', 'asignar_proyectos',
        'maquinaria', 'contrataciones', 'empresas', 'obras', 'empleados',
        'inspecciones', 'evidencias', 'informe_avance', 'publicaciones',
        'reportes_excel', 'reportes_pdf', 'reportes_estadisticos', 'usuarios',
        'permisos_rol', 'administrar_respaldos', 'bitacora',
    ):
        assert f'<option value="{valor}">' in contenido


def test_formularios_de_reportes_dejan_fechas_vacias_y_evitan_autocompletado(api_client):
    paginas = (
        ('/reportes/reporte-pdf', 'formReportePDF'),
        ('/reportes/reporte-excel', 'formReporteExcel'),
        ('/reportes/reporte-estadistico', None),
    )
    for ruta, formulario in paginas:
        respuesta = api_client.get(ruta)
        contenido = respuesta.get_data(as_text=True)
        entradas_fecha = re.findall(r'<input\b[^>]*\btype="date"[^>]*>', contenido)

        assert respuesta.status_code == 200
        assert entradas_fecha
        assert all(
            re.search(r'\bvalue="[^"]+"', entrada) is None
            for entrada in entradas_fecha
        )
        if formulario:
            assert f'id="{formulario}" autocomplete="off" data-invisap-no-auto-date' in contenido
        else:
            assert 'class="card-body mt-4 p-5" data-invisap-no-auto-date' in contenido
            assert all('autocomplete="off"' in entrada for entrada in entradas_fecha)


def test_estadisticas_con_fechas_vacias_no_aplica_filtros_de_fecha(api_client, monkeypatch):
    llamadas = []

    def obtener_stats(tipo_reporte, filtros, agrupacion):
        llamadas.append((tipo_reporte, filtros, agrupacion))
        return {'por_tipo': [{'label': 'Todos', 'valor': 3}]}

    monkeypatch.setattr(
        controller_reportesEstadistico,
        '_obtener_stats_por_tipo',
        obtener_stats,
    )
    respuesta = api_client.get(
        '/reporte-estadistico/data?tipo_reporte=solicitudes&fecha_desde=&fecha_hasta='
    )

    assert respuesta.status_code == 200
    assert llamadas == [('solicitudes', {}, 'dia')]


def test_solo_lectura_puede_ver_estadisticas_pero_no_generar_pdf(
    api_client, monkeypatch
):
    from controllers import UserController
    from models.model_seguridad import RolPermisoModel

    monkeypatch.setattr(
        UserController,
        'verificar_permiso',
        lambda modulo: modulo == 'reportes',
    )
    monkeypatch.setattr(
        UserController,
        'verificar_permiso_accion',
        lambda modulo, accion: modulo == 'reportes' and accion == 'ver',
    )
    monkeypatch.setattr(
        RolPermisoModel,
        'obtener_permisos_efectivos',
        lambda self, nombre_rol, id_usuario: [{
            'nombre': 'reportes',
            'puede_ver': 1,
            'puede_crear': 0,
            'puede_editar': 0,
            'puede_eliminar': 0,
        }],
    )
    monkeypatch.setattr(
        controller_reportesEstadistico,
        '_obtener_stats_por_tipo',
        lambda tipo_reporte, filtros, agrupacion: {
            'por_tipo': [{'label': 'Abiertas', 'valor': 2}],
        },
    )
    with api_client.session_transaction() as session:
        session['rol'] = 'Lector'
        session['id'] = 3

    vista = api_client.get('/reportes/reporte-estadistico')
    contenido = vista.get_data(as_text=True)
    datos = api_client.get('/reporte-estadistico/data?tipo_reporte=solicitudes')
    descarga = api_client.post(
        '/reporte-estadistico',
        data={'tipo_reporte': 'solicitudes'},
    )

    assert vista.status_code == 200
    assert 'id="btnDescargarPDF"' in contenido
    assert 'data-rbac-action="crear" disabled title="No tienes permiso para generar reportes."' in contenido
    assert datos.status_code == 200
    assert datos.get_json()['por_tipo'][0]['valor'] == 2
    assert descarga.status_code == 403


def test_descarga_reporte_general_genera_solo_paginas_graficas(api_client, monkeypatch):
    resumen = [{
        'modulo': 'Solicitudes',
        'tablas': [{
            'tabla': 'solicitudes',
            'total': 1,
        }],
        'total': 1,
    }]
    monkeypatch.setattr(
        controller_reportesEstadistico.modelo_estadistico,
        'obtener_resumen_modulo',
        lambda tipo_reporte: resumen,
    )
    monkeypatch.setattr(
        controller_reportesEstadistico.BitacoraService,
        'registrar_accion',
        lambda *args: True,
    )

    respuesta = api_client.post(
        '/reporte-estadistico',
        data={'tipo_reporte': 'general', 'chart1_type': 'radar'},
    )

    assert respuesta.status_code == 200
    assert respuesta.mimetype == 'application/pdf'
    assert respuesta.data.startswith(b'%PDF')


def test_descarga_pdf_rechaza_tipo_de_grafico_invalido(api_client):
    respuesta = api_client.post(
        '/reporte-estadistico',
        data={'tipo_reporte': 'general', 'chart1_type': 'grafico-invalido'},
    )

    assert respuesta.status_code == 400
    assert respuesta.get_data(as_text=True) == 'Tipo de gráfico inválido para chart1.'
