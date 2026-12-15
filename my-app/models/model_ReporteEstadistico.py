"""
ReporteEstadisticoModel — Modelo SOLID/POO para reportes estadísticos.
Implementa encapsulamiento y fachada pública sobre consultas de estadísticas.
"""

from models.base_model import BaseModel
from services.cedula_service import normalizar_filtro_cedula


class ReporteEstadisticoModel(BaseModel):
    """Modelo de reportes estadísticos con encapsulamiento (POO)."""

    MODULOS_REPORTE = {
        'solicitudes': {
            'nombre': 'Solicitudes',
            'bd': 'principal',
            'tablas': ['solicitudes', 'persona', 'particular', 'institucion', 'comunidad'],
        },
        'gravedad_obra': {
            'nombre': 'Gravedad de la Obra',
            'bd': 'principal',
            'tablas': ['gravedad_obra', 'gravedad_obra_has_prioridad'],
        },
        'prioridad': {
            'nombre': 'Prioridad',
            'bd': 'principal',
            'tablas': ['prioridad'],
        },
        'asignar_proyectos': {
            'nombre': 'Asignar Proyectos',
            'bd': 'principal',
            'tablas': ['proyecto', 'proyecto_has_maquinaria', 'proyecto_has_solicitudes'],
        },
        'maquinaria': {
            'nombre': 'Maquinaria',
            'bd': 'principal',
            'tablas': ['maquinaria'],
        },
        'contrataciones': {
            'nombre': 'Contratación',
            'bd': 'principal',
            'tablas': ['contratacion'],
        },
        'empresas': {
            'nombre': 'Empresas',
            'bd': 'principal',
            'tablas': ['empresa', 'empresa_requisito'],
        },
        'obras': {
            'nombre': 'Obras',
            'bd': 'principal',
            'tablas': ['obra', 'semaforo'],
        },
        'empleados': {
            'nombre': 'Empleados',
            'bd': 'principal',
            'tablas': ['empleados', 'catalogo_cargos'],
        },
        'inspecciones': {
            'nombre': 'Inspecciones',
            'bd': 'principal',
            'tablas': ['inspeccion'],
        },
        'evidencias': {
            'nombre': 'Evidencias',
            'bd': 'principal',
            'tablas': ['evidencia'],
        },
        'informe_avance': {
            'nombre': 'Informe Avance de Obras',
            'bd': 'principal',
            'tablas': ['avance', 'informe_avance_obra', 'recurso_obra'],
        },
        'publicaciones': {
            'nombre': 'Publicaciones',
            'bd': 'principal',
            'tablas': ['publicacion'],
        },
        'reportes_excel': {
            'nombre': 'Reportes Excel',
            'bd': 'principal',
            'tablas': [],
        },
        'reportes_pdf': {
            'nombre': 'Reportes PDF',
            'bd': 'principal',
            'tablas': [],
        },
        'reportes_estadisticos': {
            'nombre': 'Reportes Estadísticos',
            'bd': 'principal',
            'tablas': ['reporte'],
        },
        'usuarios': {
            'nombre': 'Usuarios',
            'bd': 'seguridad',
            'tablas': ['usuarios', 'notificaciones'],
        },
        'permisos_rol': {
            'nombre': 'Permisos por Rol',
            'bd': 'seguridad',
            'tablas': ['modulos', 'roles', 'roles_permisos', 'usuarios_permisos'],
        },
        'administrar_respaldos': {
            'nombre': 'Administrar Respaldos',
            'bd': 'seguridad',
            'tablas': ['administracion_respaldos'],
        },
        'bitacora': {
            'nombre': 'Bitácora',
            'bd': 'seguridad',
            'tablas': ['bitacora'],
        },
    }

    def __init__(self):
        pass

    def __seleccionar_modulos_reporte(self, tipo_reporte):
        if tipo_reporte == 'general':
            return list(self.MODULOS_REPORTE.items())
        modulo = self.MODULOS_REPORTE.get(tipo_reporte)
        if modulo is None:
            raise ValueError(f'Tipo de reporte estadístico no válido: {tipo_reporte}')
        return [(tipo_reporte, modulo)]

    def __obtener_conexion_reporte(self, base_datos):
        if base_datos == 'principal':
            return self.obtener_conexion_estricta()
        return self.obtener_conexion_seguridad()

    def obtener_resumen_modulo(self, tipo_reporte):
        """Retorna conteos por módulo/tabla sin cargar los registros completos."""
        modulos = self.__seleccionar_modulos_reporte(tipo_reporte)
        tablas_por_bd = {}
        for _, modulo in modulos:
            if modulo['tablas']:
                tablas_por_bd.setdefault(modulo['bd'], set()).update(modulo['tablas'])

        conexiones = {}
        conteos = {}
        resumen = []
        try:
            for base_datos, tablas in tablas_por_bd.items():
                conexiones[base_datos] = self.__obtener_conexion_reporte(base_datos)
                cursor = conexiones[base_datos].cursor(dictionary=True)
                try:
                    tabla_nombres = sorted(tablas)
                    consultas = [
                        f"SELECT %s AS tabla, COUNT(*) AS total FROM `{tabla}`"
                        for tabla in tabla_nombres
                    ]
                    cursor.execute(' UNION ALL '.join(consultas), tuple(tabla_nombres))
                    conteos[base_datos] = {
                        fila['tabla']: int(fila['total'])
                        for fila in cursor.fetchall()
                    }
                finally:
                    cursor.close()

            for _, modulo in modulos:
                base_datos = modulo['bd']
                tablas = [
                    {'tabla': tabla, 'total': conteos[base_datos][tabla]}
                    for tabla in modulo['tablas']
                ]
                resumen.append({
                    'modulo': modulo['nombre'],
                    'tablas': tablas,
                    'total': sum(tabla['total'] for tabla in tablas),
                })
        finally:
            for conexion in conexiones.values():
                conexion.close()
        return resumen

    # ========== MÉTODOS PRIVADOS DE BASE DE DATOS ==========

    def __ejecutar_query(self, query, params=None):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def __aplicar_filtros(self, where_clauses, params, filtros, mapeo_columnas=None):
        mapeo = mapeo_columnas or {}
        if not filtros:
            return
        for key, val in filtros.items():
            if not val and val != 0:
                continue
            if 'cedula' in key.lower():
                val = normalizar_filtro_cedula(val)
            if key in ('tipo_reporte', 'agrupacion'):
                continue
            if key not in mapeo and key not in (
                'porcentaje_avance_min', 'porcentaje_avance_max',
                'sector', 'ambito',
            ):
                continue
            columna = mapeo.get(key)
            if key == 'correo_dominio':
                where_clauses.append(f"{columna} LIKE %s")
                params.append(f"%{val}%")
            elif key.startswith('fecha_') and key.endswith('_desde'):
                where_clauses.append(f"DATE({columna}) >= %s")
                params.append(val)
            elif key.startswith('fecha_') and key.endswith('_hasta'):
                where_clauses.append(f"DATE({columna}) <= %s")
                params.append(val)
            elif key == 'porcentaje_avance_min':
                where_clauses.append(f"o.porcentaje_avance_obra >= %s")
                params.append(val)
            elif key == 'porcentaje_avance_max':
                where_clauses.append(f"o.porcentaje_avance_obra <= %s")
                params.append(val)
            elif key == 'sector':
                where_clauses.append("com.sector LIKE %s")
                params.append(f"%{val}%")
            elif key == 'ambito':
                where_clauses.append("com.ambito LIKE %s")
                params.append(f"%{val}%")
            elif key == 'estado':
                if val in ('0', '1'):
                    where_clauses.append(f"{columna} = %s")
                    params.append(int(val) if val in ('0', '1') else val)
                else:
                    where_clauses.append(f"{columna} LIKE %s")
                    params.append(f"%{val}%")
            else:
                where_clauses.append(f"{columna} LIKE %s")
                params.append(f"%{val}%")

    def __build_query(self, base_query, where_clauses):
        if where_clauses:
            return base_query + " WHERE " + " AND ".join(where_clauses)
        return base_query

    def __execute_stat_query(self, cursor, query, params):
        cursor.execute(query, params)
        return cursor.fetchall()

    def __obtener_estadisticas_solicitudes_db(self, filtros=None, agrupacion='dia'):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        params = []
        where = ["s.estado = 1", "p.estado = 1"]
        mapeo = {
            'tipo_solicitud': 's.tipo_solicitud',
            'estatus_solicitud': 's.estatus_solicitud',
            'problematica': 's.problematica',
            'cedula': 'p.cedula_persona',
            'nombre_solicitante': 'COALESCE(part.nombre, inst.razon_social, com.nombre_comunidad)',
            'fecha_desde': 's.fecha',
            'fecha_hasta': 's.fecha',
            'municipio': 'p.municipio',
            'parroquia': 'p.parroquia',
            'direccion': 'p.direccion',
            'telefono': 'p.telefono',
            'correo': 'p.correo',
            'correo_dominio': 'p.correo',
            'sector': 'com.sector',
            'ambito': 'com.ambito',
        }
        self.__aplicar_filtros(where, params, filtros, mapeo)

        try:
            stats = {}

            base_from = """
                FROM solicitudes s
                JOIN persona p ON s.persona_id_persona = p.id_persona
                LEFT JOIN particular part ON p.id_persona = part.persona_id_persona
                LEFT JOIN institucion inst ON p.id_persona = inst.persona_id_persona
                LEFT JOIN comunidad com ON p.id_persona = com.persona_id_persona
            """

            if agrupacion == 'mes':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(s.fecha, '%%Y-%%m') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(s.fecha, '%%Y-%%m') ORDER BY label ASC"
                stats['por_mes'] = self.__execute_stat_query(cursor, query, params)
            elif agrupacion == 'semana':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(s.fecha, '%%x-W%%v') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(s.fecha, '%%x-W%%v') ORDER BY label ASC"
                stats['por_semana'] = self.__execute_stat_query(cursor, query, params)
            else:
                query = self.__build_query(
                    "SELECT DATE(s.fecha) as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE(s.fecha) ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT s.tipo_solicitud as label, COUNT(*) as valor " + base_from,
                where
            ) + " GROUP BY s.tipo_solicitud"
            stats['por_tipo'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT s.estatus_solicitud as label, COUNT(*) as valor " + base_from,
                where
            ) + " GROUP BY s.estatus_solicitud"
            stats['por_estatus'] = self.__execute_stat_query(cursor, query, params)

            if filtros and any(k in filtros for k in ['municipio', 'parroquia', 'cedula', 'direccion', 'telefono', 'correo', 'sector', 'ambito']):
                query = self.__build_query(
                    "SELECT p.municipio as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY p.municipio"
                stats['por_municipio'] = self.__execute_stat_query(cursor, query, params)

                query = self.__build_query(
                    "SELECT p.parroquia as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY p.parroquia"
                stats['por_parroquia'] = self.__execute_stat_query(cursor, query, params)

                query = self.__build_query(
                    "SELECT com.sector as label, COUNT(*) as valor " + base_from + " AND com.sector IS NOT NULL AND com.sector != ''",
                    where
                ) + " GROUP BY com.sector"
                stats['por_sector'] = self.__execute_stat_query(cursor, query, params)

            return stats
        finally:
            cursor.close()
            conexion.close()

    def __obtener_estadisticas_obras_db(self, filtros=None, agrupacion='dia'):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        params = []
        where = ["o.activo = 1"]
        mapeo = {
            'titulo_obra': 'o.titulo_obra',
            'ubicacion_obra': 'o.ubicacion_obra',
            'fecha_inicio_desde': 'o.fecha_inicio',
            'fecha_inicio_hasta': 'o.fecha_inicio',
            'fecha_fin_desde': 'o.fecha_fin',
            'fecha_fin_hasta': 'o.fecha_fin',
            'semaforo_estado': 's.color',
            'contratista': 'c.empresa_ganadora',
            'criticidad': 'g.criticidad',
            'nivel_gravedad': 'g.nivel_gravedad',
            'gerente': 'e.nombre_empleado',
        }
        self.__aplicar_filtros(where, params, filtros, mapeo)

        try:
            stats = {}

            base_from = """
                FROM obra o
                JOIN semaforo s ON o.estado = s.id_semaforo
                JOIN contratacion c ON o.contratacion_id_contratacion = c.id_contratacion
                LEFT JOIN proyecto_has_solicitudes phs
                    ON phs.proyecto_codigo_proyecto = o.gestionar_proyectos_codigo_proyecto
                    AND phs.estado = 1
                LEFT JOIN solicitudes sol
                    ON sol.id_solicitudes = phs.solicitudes_id_solicitudes
                    AND sol.persona_id_persona = phs.solicitudes_persona_id_persona
                    AND sol.prioridad_id_gestion_prioridad = phs.solicitudes_prioridad_id_gestion_prioridad
                    AND sol.estado = 1
                LEFT JOIN gravedad_obra_has_prioridad ghp
                    ON ghp.prioridad_id_gestion_prioridad = sol.prioridad_id_gestion_prioridad
                    AND ghp.estado = 1
                LEFT JOIN gravedad_obra g
                    ON g.id_gravedad = ghp.gravedad_obra_id_gravedad
                    AND g.estado = 1
                LEFT JOIN avance a ON a.obra_id_obra = o.id_obra AND a.estado = 1
                LEFT JOIN empleados e ON e.id_empleados = a.gerente
            """

            if agrupacion == 'mes':
                query = self.__build_query(
                        "SELECT DATE_FORMAT(COALESCE(o.fecha_inicio, o.fecha_fin), '%%Y-%%m') as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(COALESCE(o.fecha_inicio, o.fecha_fin), '%%Y-%%m') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            elif agrupacion == 'semana':
                query = self.__build_query(
                        "SELECT DATE_FORMAT(COALESCE(o.fecha_inicio, o.fecha_fin), '%%x-W%%v') as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(COALESCE(o.fecha_inicio, o.fecha_fin), '%%x-W%%v') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            else:
                query = self.__build_query(
                        "SELECT DATE(COALESCE(o.fecha_inicio, o.fecha_fin)) as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                    where
                ) + " GROUP BY DATE(COALESCE(o.fecha_inicio, o.fecha_fin)) ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                    "SELECT s.estado as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                where
            ) + " GROUP BY s.estado"
            stats['por_estado'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                    "SELECT c.empresa_ganadora as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                where
            ) + " GROUP BY c.empresa_ganadora"
            stats['por_contratista'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                    "SELECT o.ubicacion_obra as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                where
            ) + " GROUP BY o.ubicacion_obra"
            stats['por_ubicacion'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                    "SELECT s.color as label, COUNT(DISTINCT o.id_obra) as valor " + base_from,
                where
            ) + " GROUP BY s.color"
            stats['por_semaforo_color'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                """SELECT CASE
                    WHEN o.porcentaje_avance_obra < 25 THEN '0-25%%'
                    WHEN o.porcentaje_avance_obra < 50 THEN '25-50%%'
                    WHEN o.porcentaje_avance_obra < 75 THEN '50-75%%'
                    ELSE '75-100%%'
                END as label, COUNT(DISTINCT o.id_obra) as valor """ + base_from,
                where
            ) + " GROUP BY label"
            stats['por_avance'] = self.__execute_stat_query(cursor, query, params)

            return stats
        finally:
            cursor.close()
            conexion.close()

    def __obtener_estadisticas_empleados_db(self, filtros=None, agrupacion='dia'):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        params = []
        where = ["e.estado = 1"]
        mapeo = {
            'nombre_empleado': 'e.nombre_empleado',
            'cargo': 'e.cargo',
            'fecha_ingreso_desde': 'e.fecha_ingreso',
            'fecha_ingreso_hasta': 'e.fecha_ingreso',
            'estado_empleado': 'e.estado',
            'cedula_persona': 'p.cedula_persona',
            'telefono': 'p.telefono',
            'correo': 'p.correo',
            'direccion': 'p.direccion',
            'parroquia': 'p.parroquia',
            'municipio': 'p.municipio',
            'gerencia_asignada': 'e.gerencia_asignada',
        }
        self.__aplicar_filtros(where, params, filtros, mapeo)

        try:
            stats = {}

            query = self.__build_query(
                "SELECT e.cargo as label, COUNT(*) as valor FROM empleados e",
                where
            ) + " GROUP BY e.cargo"
            stats['por_cargo'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT e.gerencia_asignada as label, COUNT(*) as valor FROM empleados e",
                where
            ) + " GROUP BY e.gerencia_asignada"
            stats['por_gerencia'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT e.estado as label, COUNT(*) as valor FROM empleados e",
                where
            ) + " GROUP BY e.estado"
            stats['por_estado'] = self.__execute_stat_query(cursor, query, params)

            base_from = "FROM empleados e"

            if agrupacion == 'mes':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(e.fecha_ingreso, '%%Y-%%m') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(e.fecha_ingreso, '%%Y-%%m') ORDER BY label ASC"
                stats['por_fecha_ingreso'] = self.__execute_stat_query(cursor, query, params)
            elif agrupacion == 'semana':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(e.fecha_ingreso, '%%x-W%%v') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(e.fecha_ingreso, '%%x-W%%v') ORDER BY label ASC"
                stats['por_fecha_ingreso'] = self.__execute_stat_query(cursor, query, params)
            else:
                query = self.__build_query(
                    "SELECT DATE(e.fecha_ingreso) as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE(e.fecha_ingreso) ORDER BY label ASC"
                stats['por_fecha_ingreso'] = self.__execute_stat_query(cursor, query, params)

            return stats
        finally:
            cursor.close()
            conexion.close()

    def __obtener_estadisticas_contrataciones_db(self, filtros=None, agrupacion='dia'):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        params = []
        where = ["c.estado = 1"]
        mapeo = {
            'empresa_ganadora': 'c.empresa_ganadora',
            'tipo_contrato': 'c.tipo_contrato',
            'modalidad': 'c.modalidad',
            'objeto': 'c.objeto',
            'fecha_registro_desde': 'c.fecha_registro',
            'fecha_registro_hasta': 'c.fecha_registro',
            'fecha_inicio_procedimiento_desde': 'c.fecha_inicio_procedimiento',
            'fecha_inicio_procedimiento_hasta': 'c.fecha_inicio_procedimiento',
            'fecha_adjudicacion_desde': 'c.fecha_adjudicacion',
            'fecha_adjudicacion_hasta': 'c.fecha_adjudicacion',
            'numero_contrato': 'c.numero_contrato',
        }
        self.__aplicar_filtros(where, params, filtros, mapeo)

        try:
            stats = {}

            query = self.__build_query(
                "SELECT c.tipo_contrato as label, COUNT(*) as valor FROM contratacion c",
                where
            ) + " GROUP BY c.tipo_contrato"
            stats['por_tipo'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT c.modalidad as label, COUNT(*) as valor FROM contratacion c",
                where
            ) + " GROUP BY c.modalidad"
            stats['por_modalidad'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT c.objeto as label, COUNT(*) as valor FROM contratacion c",
                where
            ) + " GROUP BY c.objeto"
            stats['por_objeto'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT c.estado as label, COUNT(*) as valor FROM contratacion c",
                where
            ) + " GROUP BY c.estado"
            stats['por_estado'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT c.empresa_ganadora as label, COUNT(*) as valor FROM contratacion c",
                where
            ) + " GROUP BY c.empresa_ganadora"
            stats['por_empresa'] = self.__execute_stat_query(cursor, query, params)

            base_from = "FROM contratacion c"

            if agrupacion == 'mes':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(c.fecha_registro, '%%Y-%%m') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(c.fecha_registro, '%%Y-%%m') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            elif agrupacion == 'semana':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(c.fecha_registro, '%%x-W%%v') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(c.fecha_registro, '%%x-W%%v') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            else:
                query = self.__build_query(
                    "SELECT DATE(c.fecha_registro) as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE(c.fecha_registro) ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)

            return stats
        finally:
            cursor.close()
            conexion.close()

    def __obtener_estadisticas_publicaciones_db(self, filtros=None, agrupacion='dia'):
        conexion = self.obtener_conexion_estricta()
        cursor = conexion.cursor(dictionary=True)
        params = []
        where = ["estado = 1"]
        mapeo = {
            'titulo_publicacion': 'titulo_publicacion',
            'nombre_responsable': 'nombre_responsable',
            'tipo_publicacion': 'tipo_publicacion',
            'fecha_publicacion_desde': 'fecha_publicacion',
            'fecha_publicacion_hasta': 'fecha_publicacion',
        }
        self.__aplicar_filtros(where, params, filtros, mapeo)

        try:
            stats = {}

            query = self.__build_query(
                "SELECT tipo_publicacion as label, COUNT(*) as valor FROM publicacion",
                where
            ) + " GROUP BY tipo_publicacion"
            stats['por_tipo'] = self.__execute_stat_query(cursor, query, params)

            query = self.__build_query(
                "SELECT nombre_responsable as label, COUNT(*) as valor FROM publicacion",
                where
            ) + " GROUP BY nombre_responsable"
            stats['por_autor'] = self.__execute_stat_query(cursor, query, params)

            base_from = "FROM publicacion"

            if agrupacion == 'mes':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(fecha_publicacion, '%%Y-%%m') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(fecha_publicacion, '%%Y-%%m') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            elif agrupacion == 'semana':
                query = self.__build_query(
                    "SELECT DATE_FORMAT(fecha_publicacion, '%%x-W%%v') as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE_FORMAT(fecha_publicacion, '%%x-W%%v') ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)
            else:
                query = self.__build_query(
                    "SELECT DATE(fecha_publicacion) as label, COUNT(*) as valor " + base_from,
                    where
                ) + " GROUP BY DATE(fecha_publicacion) ORDER BY label ASC"
                stats['por_fecha'] = self.__execute_stat_query(cursor, query, params)

            return stats
        finally:
            cursor.close()
            conexion.close()

    # ========== MÉTODOS PÚBLICOS (Fachada) ==========

    def obtener_estadisticas_solicitudes(self, filtros=None, agrupacion='dia'):
        """Método público fachada para estadísticas de solicitudes."""
        return self.__obtener_estadisticas_solicitudes_db(filtros, agrupacion)

    def obtener_estadisticas_obras(self, filtros=None, agrupacion='dia'):
        """Método público fachada para estadísticas de obras."""
        return self.__obtener_estadisticas_obras_db(filtros, agrupacion)

    def obtener_estadisticas_empleados(self, filtros=None, agrupacion='dia'):
        """Método público fachada para estadísticas de empleados."""
        return self.__obtener_estadisticas_empleados_db(filtros, agrupacion)

    def obtener_estadisticas_contrataciones(self, filtros=None, agrupacion='dia'):
        """Método público fachada para estadísticas de contrataciones."""
        return self.__obtener_estadisticas_contrataciones_db(filtros, agrupacion)

    def obtener_estadisticas_publicaciones(self, filtros=None, agrupacion='dia'):
        """Método público fachada para estadísticas de publicaciones."""
        return self.__obtener_estadisticas_publicaciones_db(filtros, agrupacion)
