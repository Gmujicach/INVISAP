from models.model_proyecto import ProyectoModel
from services.bitacora_service import BitacoraService
from services.notificacion_flujo_service import notificar_proyecto_creado
from flask import request


def _validar_input(datos, es_actualizacion=False):
   
    if not isinstance(datos, dict):
        return False
    
    
    codigo = datos.get('Codigo_p')
    if not codigo or not str(codigo).strip():
        return False
        
   
    if len(str(codigo).strip()) < 3 or len(str(codigo).strip()) > 20:
        return False
        
    return True



def registrar_proyecto_controller(datos, session_flask):
    if not _validar_input(datos):
        return {'success': False, 'message': 'Datos inválidos'} 

    modelo = ProyectoModel()
    try:
        resultado = modelo.registrar(datos)
        if resultado:
            codigo_proy = datos.get('Codigo_p')
            BitacoraService.registrar_accion(
                session_flask, 'Proyectos', 'CREAR',
                f'Registró un nuevo proyecto con código: {codigo_proy}'
            )
            # Flujo: el proyecto nuevo se avisa a Contrataciones (siguiente paso)
            datos_notificacion = dict(datos)
            try:
                proyecto_db = modelo.obtener_por_id(codigo_proy) or {}
                datos_notificacion.update({
                    k: v for k, v in proyecto_db.items()
                    if k in ('nombre_proyectista', 'ids_solicitudes', 'estimacion_costo', 'codigo_proyecto')
                })
            except Exception:
                pass
            notificar_proyecto_creado(datos_notificacion, session_flask)
            return {'success': True, 'message': 'Proyecto registrado correctamente'}
        return {'success': False, 'message': 'Error al registrar el proyecto'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def listar_proyectos_controller(session_flask):
    modelo = ProyectoModel()
    proyectos = modelo.obtener_todos()
    contadores = modelo.obtener_contadores()
    
    if session_flask.get('ignorar_proximo_ver'):
        session_flask.pop('ignorar_proximo_ver', None)
        return proyectos, contadores

    BitacoraService.registrar_accion(
        session_flask, 'Proyectos', 'VER',
        'Accedió al módulo de Gestión de Proyectos'
    )
    
    return proyectos, contadores

def actualizar_proyecto_controller(codigo_proyecto_actual, datos, session_flask):
   
    if not codigo_proyecto_actual or not _validar_input(datos, es_actualizacion=True):
        return False
        
    modelo = ProyectoModel()
    resultado = modelo.actualizar(codigo_proyecto_actual, datos)
    
    if resultado:
        codigo_nuevo = datos.get('Codigo_p', codigo_proyecto_actual)
        BitacoraService.registrar_accion(
            session_flask, 'Proyectos', 'EDITAR',
            f'Modificó el proyecto. Código anterior: {codigo_proyecto_actual} -> Nuevo: {codigo_nuevo}'
        )
        return True
        
    return False

def eliminar_proyecto_controller(codigo_proyecto, session_flask):

    if not codigo_proyecto or not str(codigo_proyecto).strip():
        return False
        
    modelo = ProyectoModel()
    resultado = modelo.eliminar(codigo_proyecto)
    
    if resultado:
        BitacoraService.registrar_accion(
            session_flask, 'Proyectos', 'ELIMINAR',
            f'Eliminó permanentemente el proyecto con código: {codigo_proyecto}'
        )
    return resultado