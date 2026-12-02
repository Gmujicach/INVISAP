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
