from flask import Blueprint, render_template, request, session, redirect, url_for, flash, Response, jsonify
import matplotlib
matplotlib.use('Agg')
from io import BytesIO
from datetime import datetime
import math
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from PIL import Image, ImageDraw, ImageFont

from models.model_ReporteEstadistico import ReporteEstadisticoModel
from services.bitacora_service import BitacoraService

reporte_estadistico_bp = Blueprint('reporte_estadistico_bp', __name__, template_folder='../vista')
modelo_estadistico = ReporteEstadisticoModel()

PAGE_W, PAGE_H = 792, 612
MARGIN = 36

STAT_TITLES = {
    'por_tipo': 'Distribución por Tipo',
    'por_estatus': 'Distribución por Estatus',
    'por_fecha': 'Tendencia por Fecha',
    'por_municipio': 'Distribución por Municipio',
    'por_parroquia': 'Distribución por Parroquia',
    'por_estado': 'Distribución por Estado',
    'por_contratista': 'Distribución por Contratista',
    'por_ubicacion': 'Distribución por Ubicación',
    'por_semaforo_color': 'Distribución por Color de Semáforo',
    'por_avance': 'Distribución por Porcentaje de Avance',
    'por_cargo': 'Distribución por Cargo',
    'por_gerencia': 'Distribución por Gerencia',
    'por_fecha_ingreso': 'Tendencia por Fecha de Ingreso',
    'por_modalidad': 'Distribución por Modalidad',
    'por_objeto': 'Distribución por Objeto',
    'por_empresa': 'Distribución por Empresa',
    'por_autor': 'Distribución por Autor',
    'por_tipo_pub': 'Distribución por Tipo de Publicación',
    'por_modulo': 'Registros por Módulo',
    'por_tabla': 'Registros por Tabla',
}

STAT_COLORS = {
    'por_tipo': '#0d6efd',
    'por_estatus': '#198754',
    'por_fecha': '#dc3545',
    'por_municipio': '#0d6efd',
    'por_parroquia': '#6610f2',
    'por_estado': '#198754',
    'por_contratista': '#fd7e14',
    'por_ubicacion': '#20c997',
    'por_semaforo_color': '#dc3545',
    'por_avance': '#6610f2',
    'por_cargo': '#0d6efd',
    'por_gerencia': '#198754',
    'por_fecha_ingreso': '#dc3545',
    'por_modalidad': '#fd7e14',
    'por_objeto': '#20c997',
    'por_empresa': '#6610f2',
    'por_autor': '#0d6efd',
    'por_tipo_pub': '#dc3545',
}

TIPOS_GRAFICO_VALIDOS = {'bar', 'line', 'pie', 'doughnut', 'polarArea', 'radar'}


def obtener_fuente(tamano):
    try:
        return ImageFont.truetype("arial.ttf", tamano)
    except Exception as e:
        print(f"[ControllerEstadistico] Error cargando fuente: {e}")
        return ImageFont.load_default()


def _dibujar_grafico_estadistico(ax, labels, valores, titulo, color_hex, tipo_grafico):
    if tipo_grafico not in TIPOS_GRAFICO_VALIDOS:
        tipo_grafico = 'bar'
    if not labels or not any(valores):
        ax.text(0.5, 0.5, 'Sin registros para graficar', ha='center', va='center', transform=ax.transAxes)
        ax.set_axis_off()
    elif tipo_grafico == 'bar':
        ax.bar(labels, valores, color=color_hex)
        ax.set_ylabel('Cantidad')
        ax.tick_params(axis='x', labelrotation=35, labelsize=7)
        ax.grid(axis='y', linestyle='--', alpha=0.4)
    elif tipo_grafico == 'line':
        fechas = []
        for label in labels:
            try:
                fechas.append(datetime.strptime(label, '%d/%m/%Y'))
            except (TypeError, ValueError):
                fechas = []
                break
        if fechas:
            ax.plot(fechas, valores, color=color_hex, marker='o')
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m/%Y'))
        else:
            indices = list(range(len(labels)))
            ax.plot(indices, valores, color=color_hex, marker='o')
            ax.set_xticks(indices)
            ax.set_xticklabels(labels, rotation=35, ha='right', fontsize=7)
        ax.set_ylabel('Cantidad')
        ax.grid(axis='y', linestyle='--', alpha=0.4)
    elif tipo_grafico in ('pie', 'doughnut'):
        paleta = plt.get_cmap('Blues')
        colores = [paleta(0.4 + (0.5 * indice / max(1, len(labels) - 1))) for indice in range(len(labels))]
        ax.pie(
            valores,
            labels=labels,
            colors=colores,
            autopct='%1.0f%%',
            startangle=90,
            wedgeprops={'width': 0.42, 'edgecolor': 'white'} if tipo_grafico == 'doughnut' else None,
        )
        if tipo_grafico == 'doughnut':
            ax.text(0, 0, str(sum(valores)), ha='center', va='center', fontweight='bold')
    elif tipo_grafico == 'polarArea':
        ancho = (2 * math.pi) / len(labels)
        angulos = [ancho * indice for indice in range(len(labels))]
        ax.bar(angulos, valores, width=ancho * 0.9, color=[color_hex] * len(labels), alpha=0.75)
        ax.set_xticks(angulos)
        ax.set_xticklabels(labels, fontsize=7)
        ax.set_theta_zero_location('N')
        ax.set_theta_direction(-1)
    else:
        angulos = [2 * math.pi * indice / len(labels) for indice in range(len(labels))]
        ax.plot(angulos + [angulos[0]], valores + [valores[0]], color=color_hex, marker='o')
        ax.fill(angulos + [angulos[0]], valores + [valores[0]], color=color_hex, alpha=0.25)
        ax.set_xticks(angulos)
        ax.set_xticklabels(labels, fontsize=7)
        ax.set_ylim(bottom=0)

    ax.set_title(titulo, fontsize=9, fontweight='bold', pad=8)


def generar_grafico_estadistico(labels, valores, titulo, color_hex, tipo_grafico='bar'):
    fig = plt.figure(figsize=(8, 3.2))
    ax = fig.add_subplot(111, projection='polar' if tipo_grafico in ('polarArea', 'radar') else None)
    _dibujar_grafico_estadistico(ax, labels, valores, titulo, color_hex, tipo_grafico)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format='png', dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return Image.open(buffer)


def generar_pagina_pdf(tipo_reporte, stats, agrupacion='dia', tipos_grafico=None):
    pagina = Image.new('RGB', (PAGE_W, PAGE_H), 'white')
    draw = ImageDraw.Draw(pagina)

    font_titulo = obtener_fuente(18)
    font_subtitulo = obtener_fuente(13)
    font_encabezado = obtener_fuente(10)
    font_normal = obtener_fuente(11)
    font_pie = obtener_fuente(9)

    draw.text((PAGE_W / 2, 50), 'GOBERNACIÓN DEL ESTADO LARA - INVILARA', fill='black', font=font_titulo, anchor='mt')
    draw.text((PAGE_W / 2, 78), 'REPORTE ESTADÍSTICO', fill='black', font=font_subtitulo, anchor='mt')
    draw.text((PAGE_W - MARGIN, 98), f'Fecha de Emisión: {datetime.now().strftime("%d/%m/%Y %H:%M")}', fill='black', font=font_encabezado, anchor='rt')
    draw.line((MARGIN, 115, PAGE_W - MARGIN, 115), fill='black', width=1)

    y = 130
    draw.text((PAGE_W / 2, y), f'ANÁLISIS ESTADÍSTICO DE {tipo_reporte}', fill='black', font=font_subtitulo, anchor='mt')
    y += 28

    agrupacion_texto = {'mes': 'por Mes', 'semana': 'por Semana'}.get(agrupacion, 'por Día')

    graficos = []
    tipos_grafico = tipos_grafico or {}
    for indice, (key, items) in enumerate(stats.items()):
        if not items:
            continue
        labels = [str(d['label']) for d in items]
        valores = [int(d['valor']) for d in items]
        titulo = STAT_TITLES.get(key, key.replace('_', ' ').title())
        if key in ('por_fecha', 'por_fecha_ingreso', 'por_mes', 'por_semana'):
            titulo = f'{titulo} {agrupacion_texto}'
        color = STAT_COLORS.get(key, '#0d6efd')

        default_type = 'line' if key in ('por_fecha', 'por_fecha_ingreso', 'por_mes', 'por_semana') else (
            'pie' if len(labels) <= 2 else 'bar'
        )
        tipo_grafico = tipos_grafico.get(f'chart{indice + 1}', default_type)
        graficos.append(generar_grafico_estadistico(labels, valores, titulo, color, tipo_grafico))

    grafico_h = 280
    grafico_w = 468
    pagina_num = 1

    for img in graficos:
        img.thumbnail((grafico_w, grafico_h))
        pos_x = (PAGE_W - grafico_w) // 2
        if y + grafico_h > PAGE_H - 80:
            draw.text((PAGE_W / 2, PAGE_H - 50), f'Página {pagina_num}', fill='black', font=font_pie, anchor='mt')
            yield pagina
            pagina_num += 1
            pagina = Image.new('RGB', (PAGE_W, PAGE_H), 'white')
            draw = ImageDraw.Draw(pagina)
            y = 80
            draw.text((MARGIN, y), f'ANÁLISIS ESTADÍSTICO DE {tipo_reporte}', fill='black', font=font_subtitulo)
            y += 28
        pagina.paste(img, (pos_x, y))
        y += grafico_h + 20

    draw.text((PAGE_W / 2, PAGE_H - 50), f'Página {pagina_num}', fill='black', font=font_pie, anchor='mt')
    yield pagina


def generar_pagina_graficos_modulo(modulo, pagina_num):
    pagina = Image.new('RGB', (PAGE_W, PAGE_H), 'white')
    draw = ImageDraw.Draw(pagina)
    titulo = f"REPORTE GENERAL - {modulo['modulo']}"
    draw.text((PAGE_W / 2, 28), 'GOBERNACIÓN DEL ESTADO LARA - INVILARA', fill='black', font=obtener_fuente(15), anchor='mt')
    draw.text((PAGE_W / 2, 52), titulo, fill='black', font=obtener_fuente(12), anchor='mt')
    draw.text((PAGE_W - MARGIN, 70), f'Fecha de Emisión: {datetime.now().strftime("%d/%m/%Y %H:%M")}', fill='black', font=obtener_fuente(9), anchor='rt')
    draw.line((MARGIN, 82, PAGE_W - MARGIN, 82), fill='black', width=1)

    labels = [tabla['tabla'] for tabla in modulo['tablas']]
    valores = [tabla['total'] for tabla in modulo['tablas']]
    tipos = [
        ('bar', 'Barras'),
        ('line', 'Líneas'),
        ('pie', 'Circular'),
        ('doughnut', 'Dona'),
        ('polarArea', 'Polar'),
        ('radar', 'Radar'),
    ]
    figura = plt.figure(figsize=(10.5, 6.0))
    for indice, (tipo_grafico, nombre_grafico) in enumerate(tipos, start=1):
        proyeccion = 'polar' if tipo_grafico in ('polarArea', 'radar') else None
        ax = figura.add_subplot(2, 3, indice, projection=proyeccion)
        _dibujar_grafico_estadistico(
            ax,
            labels,
            valores,
            f'Registros por tabla - {nombre_grafico}',
            '#0d6efd',
            tipo_grafico,
        )
    figura.tight_layout(pad=1.5)
    buffer = BytesIO()
    figura.savefig(buffer, format='png', dpi=100)
    plt.close(figura)
    buffer.seek(0)
    imagen = Image.open(buffer).convert('RGB')
    imagen.thumbnail((PAGE_W - 2 * MARGIN, 440))
    pagina.paste(imagen, ((PAGE_W - imagen.width) // 2, 125))
    imagen.close()
    buffer.close()
    draw.text((PAGE_W / 2, PAGE_H - 24), f'Página {pagina_num}', fill='black', font=obtener_fuente(9), anchor='mt')
    return pagina


def generar_paginas_reporte_modulos(tipo_reporte, resumen, tipos_grafico=None):
    tipos_grafico = tipos_grafico or {}
    tipo_chart = tipos_grafico.get('chart1', 'bar')
    pagina_num = 1
    for modulo in resumen:
        tablas_con_registros = [
            tabla for tabla in modulo['tablas']
            if tabla['total'] > 0
        ]
        if not tablas_con_registros:
            continue
        items = [
            {'label': tabla['tabla'], 'valor': tabla['total']}
            for tabla in tablas_con_registros
        ]
        if tipo_reporte == 'general':
            yield generar_pagina_graficos_modulo(
                {'modulo': modulo['modulo'], 'tablas': tablas_con_registros},
                pagina_num,
            )
            pagina_num += 1
            continue
        titulo_modulo = modulo['modulo']
        yield from generar_pagina_pdf(
            titulo_modulo,
            {'por_tabla': items},
            tipos_grafico={'chart1': tipo_chart},
        )


TIPO_REPORTE_LABELS = {
    'general': 'REPORTE GENERAL',
    'solicitudes': 'SOLICITUDES',
    'obras': 'OBRAS',
    'empleados': 'PERSONAL / EMPLEADOS',
    'contrataciones': 'CONTRATACIONES',
    'publicaciones': 'PUBLICACIONES',
    'gravedad_obra': 'GRAVEDAD DE LA OBRA',
    'prioridad': 'PRIORIDAD',
    'asignar_proyectos': 'ASIGNAR PROYECTOS',
    'maquinaria': 'MAQUINARIA',
    'empresas': 'EMPRESAS',
    'inspecciones': 'INSPECCIONES',
    'evidencias': 'EVIDENCIAS',
    'informe_avance': 'INFORME AVANCE DE OBRAS',
    'reportes_excel': 'REPORTES EXCEL',
    'reportes_pdf': 'REPORTES PDF',
    'reportes_estadisticos': 'REPORTES ESTADÍSTICOS',
    'usuarios': 'USUARIOS',
    'permisos_rol': 'PERMISOS POR ROL',
    'administrar_respaldos': 'ADMINISTRAR RESPALDOS',
    'bitacora': 'BITÁCORA',
}

REPORTES_CON_ESTADISTICAS_PROPIAS = {
    'solicitudes', 'obras', 'empleados', 'contrataciones', 'publicaciones'
}


def _obtener_stats_por_tipo(tipo_reporte, filtros, agrupacion='dia'):
    if tipo_reporte == 'general' or (
        tipo_reporte in modelo_estadistico.MODULOS_REPORTE
        and tipo_reporte not in REPORTES_CON_ESTADISTICAS_PROPIAS
    ):
        resumen = modelo_estadistico.obtener_resumen_modulo(tipo_reporte)
        if tipo_reporte == 'general':
            return {
                'por_modulo': [
                    {'label': seccion['modulo'], 'valor': seccion['total']}
                    for seccion in resumen
                ]
            }
        tablas = [
            {'label': tabla['tabla'], 'valor': tabla['total']}
            for seccion in resumen
            for tabla in seccion['tablas']
        ]
        return {'por_tabla': tablas or [{'label': 'Sin datos persistidos', 'valor': 0}]}

    if tipo_reporte == 'solicitudes':
        return modelo_estadistico.obtener_estadisticas_solicitudes(filtros, agrupacion)
    elif tipo_reporte == 'obras':
        return modelo_estadistico.obtener_estadisticas_obras(filtros, agrupacion)
    elif tipo_reporte == 'empleados':
        return modelo_estadistico.obtener_estadisticas_empleados(filtros, agrupacion)
    elif tipo_reporte == 'contrataciones':
        return modelo_estadistico.obtener_estadisticas_contrataciones(filtros, agrupacion)
    elif tipo_reporte == 'publicaciones':
        return modelo_estadistico.obtener_estadisticas_publicaciones(filtros, agrupacion)
    return modelo_estadistico.obtener_estadisticas_solicitudes(filtros, agrupacion)


def _colectar_filtros_form():
    campos_posibles = [
        'tipo_solicitud', 'estatus_solicitud', 'problematica', 'cedula', 'nombre_solicitante',
        'fecha_desde', 'fecha_hasta', 'municipio', 'parroquia', 'direccion', 'telefono', 'correo',
        'sector', 'ambito', 'correo_dominio',
        'nombre_empleado', 'cargo', 'fecha_ingreso_desde', 'fecha_ingreso_hasta', 'estado_empleado',
        'cedula_persona', 'gerencia_asignada', 'tipo_contrato', 'modalidad', 'objeto',
        'fecha_registro_desde', 'fecha_registro_hasta', 'fecha_inicio_procedimiento_desde',
        'fecha_inicio_procedimiento_hasta', 'fecha_adjudicacion_desde', 'fecha_adjudicacion_hasta',
        'numero_contrato',
        'titulo_obra', 'ubicacion_obra', 'fecha_inicio_desde', 'fecha_inicio_hasta',
        'fecha_fin_desde', 'fecha_fin_hasta', 'semaforo_estado', 'contratista',
        'criticidad', 'nivel_gravedad', 'gerente',
        'titulo_publicacion', 'nombre_responsable', 'tipo_publicacion',
        'fecha_publicacion_desde', 'fecha_publicacion_hasta',
        'apellido', 'nombre', 'rol',
    ]
    filtros = {}
    for campo in campos_posibles:
        val = request.form.get(campo, '').strip()
        if val:
            filtros[campo] = val
    return filtros


def _colectar_tipos_grafico_form():
    valores_predeterminados = {'chart1': 'bar', 'chart2': 'bar', 'chart3': 'line'}
    tipos_grafico = {}
    for chart, predeterminado in valores_predeterminados.items():
        tipo = request.form.get(f'{chart}_type')
        if tipo is None:
            tipo = predeterminado
        else:
            tipo = tipo.strip()
            if tipo not in TIPOS_GRAFICO_VALIDOS:
                raise ValueError(f'Tipo de gráfico inválido para {chart}.')
        tipos_grafico[chart] = tipo
    return tipos_grafico


@reporte_estadistico_bp.route('/reporte-estadistico', methods=['GET', 'POST'])
def generarReporteEstadistico():
    if 'conectado' not in session:
        flash('Primero debes iniciar sesión.', 'error')
        return redirect(url_for('login_bp.inicio'))

    tipo_reporte = 'solicitudes'
    filtros = None
    agrupacion = 'dia'
    tipos_grafico = {'chart1': 'bar', 'chart2': 'bar', 'chart3': 'line'}
    if request.method == 'POST':
        tipo_reporte = request.form.get('tipo_reporte', 'solicitudes').strip().lower()
        agrupacion = request.form.get('agrupacion', 'dia').strip().lower()
        filtros = _colectar_filtros_form()
        try:
            tipos_grafico = _colectar_tipos_grafico_form()
        except ValueError as error:
            return Response(str(error), mimetype='text/plain; charset=utf-8', status=400)
    else:
        tipo_reporte = request.args.get('tipo_reporte', 'solicitudes').strip().lower()
        agrupacion = request.args.get('agrupacion', 'dia').strip().lower()

    if agrupacion not in {'dia', 'semana', 'mes'}:
        return Response(
            'Agrupación temporal inválida.',
            mimetype='text/plain; charset=utf-8',
            status=400,
        )

    # La etiqueta se resuelve siempre: el reporte puede pedirse por GET
    # (descarga directa) o por POST (formulario de la vista).
    tipo_reporte_label = TIPO_REPORTE_LABELS.get(tipo_reporte)
    if tipo_reporte_label is None:
        return Response(
            'Tipo de reporte estadístico inválido.',
            mimetype='text/plain; charset=utf-8',
            status=400,
        )

    if tipo_reporte == 'general' or (
        tipo_reporte in modelo_estadistico.MODULOS_REPORTE
        and tipo_reporte not in REPORTES_CON_ESTADISTICAS_PROPIAS
    ):
        resumen = modelo_estadistico.obtener_resumen_modulo(tipo_reporte)
        paginas = list(generar_paginas_reporte_modulos(tipo_reporte, resumen, tipos_grafico))
    else:
        stats = _obtener_stats_por_tipo(tipo_reporte, filtros, agrupacion)
        paginas = list(generar_pagina_pdf(tipo_reporte_label, stats, agrupacion, tipos_grafico))

    if not paginas:
        return Response(
            'No hay datos para generar el reporte estadístico.',
            mimetype='text/plain; charset=utf-8',
            status=204
        )

    pdf_buffer = BytesIO()
    paginas[0].save(pdf_buffer, format='PDF', resolution=150.0, save_all=True, append_images=paginas[1:])
    pdf_buffer.seek(0)

    BitacoraService.registrar_accion(
        session, 'Reportes', 'VER',
        f'Generó un reporte estadístico de {tipo_reporte_label}'
    )
    return Response(
        pdf_buffer.read(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Reporte_Estadistico_{tipo_reporte}.pdf"}
    )


@reporte_estadistico_bp.route('/reporte-estadistico/data')
def datosEstadisticos():
    if 'conectado' not in session:
        return jsonify({'error': 'No autorizado'}), 401

    try:
        tipo_reporte = request.args.get('tipo_reporte', 'solicitudes').strip().lower()
        agrupacion = request.args.get('agrupacion', 'dia').strip().lower()
        if tipo_reporte not in TIPO_REPORTE_LABELS:
            return jsonify({'error': 'Tipo de reporte estadístico inválido.'}), 400
        if agrupacion not in {'dia', 'semana', 'mes'}:
            return jsonify({'error': 'Agrupación temporal inválida.'}), 400
        filtros = {}
        campos_posibles = [
            'tipo_solicitud', 'estatus_solicitud', 'problematica', 'cedula', 'nombre_solicitante',
            'fecha_desde', 'fecha_hasta', 'municipio', 'parroquia', 'direccion', 'telefono', 'correo',
            'sector', 'ambito', 'correo_dominio',
            'nombre_empleado', 'cargo', 'fecha_ingreso_desde', 'fecha_ingreso_hasta', 'estado_empleado',
            'cedula_persona', 'gerencia_asignada', 'tipo_contrato', 'modalidad', 'objeto',
            'fecha_registro_desde', 'fecha_registro_hasta', 'fecha_inicio_procedimiento_desde',
            'fecha_inicio_procedimiento_hasta', 'fecha_adjudicacion_desde', 'fecha_adjudicacion_hasta',
            'numero_contrato',
            'titulo_obra', 'ubicacion_obra', 'fecha_inicio_desde', 'fecha_inicio_hasta',
            'fecha_fin_desde', 'fecha_fin_hasta', 'semaforo_estado', 'contratista',
            'criticidad', 'nivel_gravedad', 'gerente',
            'titulo_publicacion', 'nombre_responsable', 'tipo_publicacion',
            'fecha_publicacion_desde', 'fecha_publicacion_hasta',
            'apellido', 'nombre', 'rol',
        ]
        for campo in campos_posibles:
            val = request.args.get(campo, '').strip()
            if val:
                filtros[campo] = val

        stats = _obtener_stats_por_tipo(tipo_reporte, filtros, agrupacion)

        result = {}
        for key, items in stats.items():
            if items:
                result[key] = [
                    {'label': str(item['label']), 'valor': int(item['valor'])}
                    for item in items
                ]

        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
