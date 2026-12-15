"""
notificacion_flujo_service — Notificaciones del flujo de trabajo del sistema.

El sistema sigue una secuencia entre módulos:

    Solicitud → Proyecto → Contratación → Obra → Inspección → Publicación

Cuando se crea un registro en un módulo, se notifica a las personas que
pueden actuar en el módulo SIGUIENTE (según sus permisos efectivos), con un
mensaje informativo que identifica el registro de origen, sus datos clave y
la acción que se espera de ellas. El autor de la acción nunca se notifica a
sí mismo. Ninguna función de este servicio lanza excepciones: una falla de
notificación jamás debe interrumpir el registro que la originó.
"""
import re

from models.model_notificacion import NotificacionModel

# Módulo siguiente de cada paso del flujo: (permiso a buscar, módulo visible
# en la notificación, roles de respaldo si la tabla de permisos no devuelve
# destinatarios, enlace de gestión del módulo siguiente).
FLUJO = {
    'solicitud': (
        'proyectos', 'Proyectos',
        ['Proyectista', 'Presidente', 'Administrador', 'Super Usuario'],
        '/gestionar-proyectos',
    ),
    'proyecto': (
        'contrataciones', 'Contrataciones',
        ['Presidente', 'Administrador', 'Super Usuario'],
        '/contrataciones',
    ),
    'contratacion': (
        'obras', 'Obras',
        ['Gerente', 'Inspector', 'Proyectista', 'Presidente', 'Administrador', 'Super Usuario'],
        '/gestionar-obras',
    ),
    'obra': (
        'inspecciones', 'Inspecciones',
        ['Inspector', 'Presidente', 'Administrador', 'Super Usuario'],
        '/inspecciones',
    ),
    'inspeccion': (
        'publicaciones', 'Publicaciones',
        ['Gerente', 'Presidente', 'Administrador', 'Super Usuario'],
        '/lista-publicaciones',
    ),
    'informe': (
        'publicaciones', 'Publicaciones',
        ['Gerente', 'Presidente', 'Administrador', 'Super Usuario'],
        '/lista-publicaciones',
    ),
    'publicacion': (
        'publicaciones', 'Publicaciones',
        ['Gerente', 'Presidente', 'Administrador', 'Super Usuario'],
        '/lista-publicaciones',
    ),
}


def _limpiar(texto, maximo=90):
    """Texto de un solo espacio, sin saltos, recortado para el mensaje."""
    limpio = re.sub(r'\s+', ' ', str(texto or '')).strip()
    if len(limpio) > maximo:
        limpio = limpio[:maximo - 1].rstrip() + '…'
    return limpio


def _primero(datos, claves):
    """Primer valor no vacío entre claves alternativas de un formulario."""
    if not hasattr(datos, 'get'):
        return ''
    for clave in claves:
        valor = datos.get(clave)
        if valor is not None and str(valor).strip() != '':
            return str(valor).strip()
    return ''


def _autor_sesion(sesion):
    """(nombre, id) del autor desde la sesión Flask o un dict equivalente."""
    datos = sesion if hasattr(sesion, 'get') else {}
    if not datos:
        try:
            from flask import session as sesion_flask
            datos = sesion_flask
        except Exception:
            datos = {}
    nombre = (
        datos.get('name_surname') or datos.get('nombre')
        or datos.get('usuario') or datos.get('email_user') or ''
    )
    id_autor = datos.get('id') or datos.get('id_usuario') or datos.get('id_usuarios')
    return str(nombre), id_autor


def _destinatarios(paso, id_autor):
    """Usuarios del módulo siguiente, sin el autor y sin duplicados.

    Primero se usan los permisos efectivos (roles_permisos/usuarios_permisos);
    si esa consulta no devuelve a nadie (permisos sin sembrar), se recurre a
    los roles de respaldo asociados al módulo siguiente.
    """
    permiso, _visible, roles_respaldo, _enlace = FLUJO[paso]
    modelo = NotificacionModel()
    ids = modelo.ids_por_modulo(permiso)
    if not ids:
        ids = []
        for rol in roles_respaldo:
            ids.extend(modelo.ids_por_rol(rol))
    resultado = []
    vistos = set()
    for uid in ids:
        try:
            uid = int(uid)
        except (TypeError, ValueError):
            continue
        if uid in vistos:
            continue
        vistos.add(uid)
        try:
            if id_autor is not None and int(id_autor) == uid:
                continue
        except (TypeError, ValueError):
            pass
        resultado.append(uid)
    return resultado


def _notificar_paso(paso, titulo, mensaje, sesion, datos=None):
    """Envía la notificación del `paso` del flujo; devuelve cuántas creó."""
    _permiso, modulo_visible, _roles, enlace = FLUJO[paso]
    nombre_autor, id_autor = _autor_sesion(sesion)
    # Los datos de origen pueden traer su propio enlace/autor en pruebas.
    if hasattr(datos, 'get'):
        enlace = _primero(datos, ('_enlace_flujo',)) or enlace
    modelo = NotificacionModel()
    creadas = 0
    for uid in _destinatarios(paso, id_autor):
        if modelo.crear(uid, modulo_visible, titulo, mensaje, enlace,
                        nombre_autor, id_autor):
            creadas += 1
    return creadas


def notificar_solicitud_creada(id_solicitud, datos, sesion=None):
    """Solicitud nueva → aviso a Proyectos para que cree el proyecto."""
    try:
        tipo = _primero(datos, ('tipo_solicitud', 'tipo'))
        parroquia = _primero(datos, ('parroquia', 'com_parroquia', 'inst_parroquia', 'part_parroquia'))
        municipio = _primero(datos, ('municipio', 'com_municipio', 'inst_municipio', 'part_municipio'))
        problematica = _limpiar(_primero(datos, ('problematica', 'tipo_problematica')), 110)
        contexto = ' · '.join(p for p in (tipo, parroquia, municipio) if p)
        detalle = f" ({contexto})" if contexto else ''
        resumen = f": {problematica}" if problematica else ''
        mensaje = (
            f"Se registró la solicitud #{id_solicitud}{detalle}{resumen}. "
            "Está pendiente de revisión en Proyectos: crea el proyecto "
            "correspondiente a partir de esta solicitud."
        )
        return _notificar_paso('solicitud', 'Nueva solicitud registrada', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar solicitud creada: {e}")
        return 0


def notificar_solicitud_actualizada(id_solicitud, estatus, sesion=None, datos=None):
    """Cambio de estatus de una solicitud → aviso a Proyectos, que es quien
    debe atenderla en el siguiente paso del flujo."""
    try:
        mensaje = (
            f"La solicitud #{id_solicitud} cambió su estado a '{estatus}'. "
            "Revísala en el módulo de Proyectos para continuar con su gestión "
            "o crear el proyecto correspondiente."
        )
        return _notificar_paso('solicitud', 'Estado de solicitud actualizado', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar solicitud actualizada: {e}")
        return 0


def notificar_proyecto_creado(datos, sesion=None):
    """Proyecto nuevo → aviso a Contrataciones para registrar la contratación."""
    try:
        codigo = _primero(datos, ('codigo_proyecto', 'Codigo_p', 'codigo')) or 'sin código'
        solicitud = _primero(datos, ('solicitud_id_p', 'ids_solicitudes', 'id_solicitud'))
        estimacion = _primero(datos, ('estimacion_costo', 'estimacion_p'))
        proyectista = _primero(datos, ('nombre_proyectista',))
        origen = f" de la solicitud #{solicitud}" if solicitud else ''
        costo = f" Estimación de costo: {estimacion}." if estimacion else ''
        responsable = f" Proyectista asignado: {proyectista}." if proyectista else ''
        mensaje = (
            f"Se creó el proyecto {codigo}{origen}.{costo}{responsable} "
            "Queda listo para el siguiente paso: registra su contratación "
            "en el módulo de Contrataciones."
        )
        return _notificar_paso('proyecto', 'Proyecto creado — listo para contratación', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar proyecto creado: {e}")
        return 0


def notificar_contratacion_creada(datos, sesion=None):
    """Contratación nueva → aviso a Obras para crear la obra asociada."""
    try:
        numero = _primero(datos, ('numero_contrato',)) or 'sin número'
        empresa = _primero(datos, ('empresa_ganadora', 'nombre_empresa'))
        descripcion = _limpiar(_primero(datos, ('descripcion',)), 90)
        monto = _primero(datos, ('monto',))
        empresa_txt = f" con la empresa {empresa}" if empresa else ''
        monto_txt = f" por un monto de {monto}" if monto else ''
        resumen = f" ({descripcion})" if descripcion else ''
        mensaje = (
            f"Se registró la contratación {numero}{empresa_txt}{monto_txt}{resumen}. "
            "Queda lista para el siguiente paso: crea la obra asociada en "
            "el módulo de Obras seleccionando esta contratación."
        )
        return _notificar_paso('contratacion', 'Contratación registrada — lista para obra', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar contratación creada: {e}")
        return 0


def notificar_obra_creada(datos, sesion=None):
    """Obra nueva → aviso a Inspecciones para inspeccionarla."""
    try:
        titulo = _primero(datos, ('titulo_obra',)) or f"Obra #{_primero(datos, ('id_obra',))}"
        ubicacion = _primero(datos, ('ubicacion_obra', 'ubicacion'))
        proyecto = _primero(datos, ('gestionar_proyectos_codigo_proyecto', 'codigo_proyecto'))
        avance = _primero(datos, ('porcentaje_avance_obra', 'porcentaje_avance'))
        ubicacion_txt = f" en {ubicacion}" if ubicacion else ''
        proyecto_txt = f" (proyecto {proyecto})" if proyecto else ''
        avance_txt = f" Avance inicial: {avance}%." if avance else ''
        mensaje = (
            f"Se creó la obra '{titulo}'{ubicacion_txt}{proyecto_txt}.{avance_txt} "
            "Requiere inspección: regístrala en el módulo de Inspecciones "
            "asociada a esta obra."
        )
        return _notificar_paso('obra', 'Obra creada — requiere inspección', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar obra creada: {e}")
        return 0


def notificar_inspeccion_creada(id_inspeccion, datos, sesion=None):
    """Inspección nueva → aviso a Publicaciones para publicar su resultado."""
    try:
        tipo = _primero(datos, ('tipo_inspeccion', 'tipo'))
        fecha = _primero(datos, ('fecha_inspeccion', 'fecha'))
        obra = _primero(datos, ('obra_id_obra', 'id_obra'))
        observaciones = _limpiar(_primero(datos, ('observaciones',)), 100)
        tipo_txt = f" ({tipo})" if tipo else ''
        fecha_txt = f" del {fecha}" if fecha else ''
        obra_txt = f" sobre la obra #{obra}" if obra else ''
        resumen = f": {observaciones}" if observaciones else ''
        mensaje = (
            f"Se registró la inspección #{id_inspeccion}{tipo_txt}{fecha_txt}{obra_txt}{resumen}. "
            "Con este paso culmina la cadena de gestión: publica el resultado "
            "de la inspección en el módulo de Publicaciones."
        )
        return _notificar_paso('inspeccion', 'Inspección registrada — lista para publicar', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar inspección creada: {e}")
        return 0


def notificar_informe_creado(id_informe, datos, sesion=None):
    """Informe de avance nuevo → aviso a Publicaciones (la publicación se
    crea a partir de un informe, por lo que este es su paso previo directo)."""
    try:
        tipo = _primero(datos, ('tipo_informe', 'tipo'))
        porcentaje = _primero(datos, ('porcentaje_avance',))
        observaciones = _limpiar(_primero(datos, ('observaciones',)), 100)
        tipo_txt = f" ({tipo})" if tipo else ''
        avance_txt = f" Avance registrado: {porcentaje}%." if porcentaje else ''
        resumen = f" {observaciones}" if observaciones else ''
        mensaje = (
            f"Se creó el informe de avance #{id_informe}{tipo_txt}.{avance_txt}{resumen} "
            "Ya puede utilizarse en el siguiente paso: crea la publicación "
            "asociada a este informe en el módulo de Publicaciones."
        )
        return _notificar_paso('informe', 'Informe de avance creado — listo para publicar', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar informe creado: {e}")
        return 0


def notificar_publicacion_creada(datos, sesion=None):
    """Publicación nueva → aviso informativo de cierre de la cadena al
    equipo de Publicaciones (quien no la creó)."""
    try:
        titulo_pub = _primero(datos, ('titulo_publicacion', 'titulo')) or 'sin título'
        informe = _primero(datos, ('informe_avance_obra_id_informe', 'id_informe', 'evidencias'))
        tipo = _primero(datos, ('tipo_publicacion', 'tipo'))
        informe_txt = f" a partir del informe #{informe}" if informe else ''
        tipo_txt = f" ({tipo})" if tipo else ''
        mensaje = (
            f"Se publicó '{titulo_pub}'{tipo_txt}{informe_txt}. "
            "Con esta publicación se cierra la cadena Solicitud → Proyecto → "
            "Contratación → Obra → Inspección → Publicación."
        )
        return _notificar_paso('publicacion', 'Nueva publicación registrada', mensaje, sesion, datos)
    except Exception as e:
        print(f"[notificacion_flujo] Error al notificar publicación creada: {e}")
        return 0
