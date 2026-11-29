/**
 * Validaciones Regex Frontend - Sistema INVILARA/INVISAP
 * 
 * Patrones espejo del backend (Python models/*.py) para validación en tiempo real.
 * Implementa: Ley de Hick (placeholders dorados #cca025), bordes rojo/verde,
 * validación asíncrona de selects, prevención de envío con errores.
 * 
 * Módulos cubiertos (20+):
 * - Empleados, Usuarios, Solicitudes, Empresas, Proyectos, Obras
 * - Maquinaria, Inspecciones, Evidencias, Contrataciones
 * - Prioridad, Gravedad, Gerencias, Bitácora, Publicaciones
 * - Informes de Avance, Respaldos, Seguridad, Notificaciones, Empleados
 */

(function () {
  'use strict';

  const COLOR_CORPORATIVO = '#cca025';
  const COLOR_ERROR = '#dc3545';
  const COLOR_EXITO = '#198754';

  // ============================================================
  // REGEX PATTERNS - Espejo exacto del Backend (models/*.py)
  // ============================================================
  const REGEX = {
    // --- Empleados (model_empleados.py) ---
    empleado_nombre: /^[A-ZñÑa-záéíóúÁÉÍÓÚ\s]{3,45}$/,
    empleado_gerencia: /^[A-ZñÑa-záéíóúÁÉÍÓÚ\s]{5,45}$/,
    empleado_cedula: /^\d{7,8}$/,
    empleado_telefono: /^\d{10,11}$/,
    empleado_correo: /^[\w._%+\-]+@[\w.\-]+\.[a-zA-Z]{2,}$/,
    empleado_fecha: /^\d{4}-\d{2}-\d{2}$/,

    // --- Usuarios (model_usuarios.py) ---
    usuario_nombre: /^[\w\s\.\-áéíóúÁÉÍÓÚñÑ]{3,50}$/,
    usuario_correo: /^[^@\s]+@[^@\s]+\.[^@\s]+$/,
    usuario_cedula: /^[VEJPGvejpg]-\d{7,8}-\d$/,
    usuario_password: /^(?=.*[A-Za-zÁÉÍÓÚáéíóúÑñ])(?=.*[^A-Za-z0-9ÁÉÍÓÚáéíóúÑñ]).{8,12}$/,

    // --- Solicitudes (model_solicitudes.py) ---
    solicitud_cedula: /^\d{7,10}$/,
    solicitud_telefono: /^(0414|0424|0412|0416|0426|0251)-?\d{7}$/,
    solicitud_correo: /^[\w._%+\-]+@[\w.\-]+\.[a-zA-Z]{2,}$/,
    solicitud_texto: /^[\w\s\.,\-áéíóúÁÉÍÓÚñÑ]{2,100}$/,
    solicitud_problematica: /^[\w\s\.,\!\?\-áéíóúÁÉÍÓÚñÑ]{15,500}$/,

    // --- Empresas (model_empresas.py) ---
    empresa_rif: /^[A-Za-z0-9\-]{1,12}$/,
    empresa_nombre: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{3,100}$/,
    empresa_telefono: /^[\d\s\-\(\)]{7,20}$/,
    empresa_direccion: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{5,200}$/,

    // --- Proyectos (model_proyecto.py) ---
    proyecto_codigo: /^[A-Za-z0-9\-_]{1,15}$/,
    proyecto_texto: /^[\w\s\.\,\-\#\/\(\)\:°º²ºáéíóúÁÉÍÓÚñÑ]{1,2500}$/,
    proyecto_estimacion: /^[\d\.,\s]{1,45}$/,

    // --- Obras (model_obra.py) ---
    obra_titulo: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{3,45}$/,
    obra_ubicacion: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{3,80}$/,
    obra_periodo: /^[\w\s]{1,10}$/,
    obra_numero_contrato: /^[A-Za-z0-9\-\/\.\#\s]{1,20}$/,
    obra_mediciones: /^[\w\s\.\,\-\#\/\(\)\:°º²ºáéíóúÁÉÍÓÚñÑ]{1,45}$/,
    obra_valuaciones: /^[\w\s\.\,\-\#\/\(\)\:°ºBs\.]{1,100}$/,
    obra_modificaciones: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{1,100}$/,
    obra_fecha: /^\d{4}-\d{2}-\d{2}$/,

    // --- Maquinaria (model_maquinaria.py) ---
    maquinaria_nombre: /^[\w\s\.\-áéíóúÁÉÍÓÚñÑ]{3,50}$/,

    // --- Inspecciones (model_inspeccion.py) ---
    inspeccion_fecha: /^\d{4}-\d{2}-\d{2}$/,
    inspeccion_observaciones: /^[\s\S]{5,255}$/,

    // --- Evidencias (model_evidencia.py) ---
    evidencia_nombre_archivo: /^[\w\-. áéíóúÁÉÍÓÚñÑ()]{1,100}\.[a-zA-Z0-9]{1,5}$/,
    evidencia_url: /^[a-zA-Z0-9_\-.\/]{10,90}$/,
    evidencia_etapa: /^(antes|durante|despues)$/,

    // --- Contrataciones (model_contratacion.py) ---
    contratacion_numero: /^[A-Za-z0-9\-\/\.\#\s]{1,20}$/,
    contratacion_rif: /^[A-Za-z0-9\-]{1,12}$/,
    contratacion_monto: /^[\d\.]+$/,
    contratacion_fecha: /^\d{4}-\d{2}-\d{2}$/,
    contratacion_texto: /^[\w\s\.\,\-\#\/\(\)\:áéíóúÁÉÍÓÚñÑ]{1,500}$/,

    // --- Genéricos ---
    solo_numeros: /^\d+$/,
    solo_letras_espacios: /^[A-Za-zÁÉÍÓÚáéíóúÑñ\s]+$/,
    alfanumerico_guiones: /^[A-Za-z0-9\-_]+$/,
    fecha_iso: /^\d{4}-\d{2}-\d{2}$/,
    email: /^[^@\s]+@[^@\s]+\.[^@\s]+$/,
    telefono_ve: /^(0414|0424|0412|0416|0426|0251|0422)-?\d{7}$/,
    rif_ve: /^[JVEGjveg]-\d{8,9}-\d$/,
    cedula_ve: /^\d{7,10}$/
  };

  // ============================================================
  // MENSAJES DE AYUDA (Ley de Hick - Placeholders dorados)
  // ============================================================
  const MENSAJES = {
    // Empleados
    empleado_nombre: 'Solo letras y espacios, mínimo 3, máximo 45 caracteres.',
    empleado_gerencia: 'Solo letras y espacios, mínimo 5, máximo 45 caracteres.',
    empleado_cedula: '7 a 8 dígitos numéricos (ej: 12345678).',
    empleado_telefono: '10 u 11 dígitos (ej: 04141234567).',
    empleado_correo: 'Formato: usuario@dominio.com',
    empleado_fecha: 'Formato: YYYY-MM-DD.',

    // Usuarios
    usuario_nombre: '3-50 caracteres (letras, números, espacios, . - _).',
    usuario_correo: 'Correo electrónico válido (ej: user@invilara.gob.ve).',
    usuario_cedula: 'Formato: V-12345678-9 o E-12345678-1.',
    usuario_password: 'Mín. 8, máx. 12 chars. Una letra y un símbolo obligatorios.',

    // Solicitudes
    solicitud_cedula: '7 a 10 dígitos sin puntos ni guiones.',
    solicitud_telefono: 'Formato: 04121234567 o 0412-1234567.',
    solicitud_correo: 'Correo electrónico válido.',
    solicitud_texto: '2-100 caracteres (letras, números, espacios, . , -).',
    solicitud_problematica: 'Mínimo 15 caracteres. Evite caracteres especiales.',

    // Empresas
    empresa_rif: 'RIF válido (ej: J-12345678-9). Máx 12 caracteres.',
    empresa_nombre: '3-100 caracteres. Permite símbolos básicos de dirección.',
    empresa_telefono: 'Formato: 0414-1234567 o 02511234567.',
    empresa_direccion: '5-200 caracteres. Dirección fiscal completa.',

    // Proyectos
    proyecto_codigo: '1-15 caracteres alfanuméricos, guiones y guiones bajos.',
    proyecto_texto: '1-2500 caracteres. Descripción técnica detallada.',
    proyecto_estimacion: 'Números, puntos, comas y espacios. Máx 45 chars.',

    // Obras
    obra_titulo: '3-45 caracteres. Título descriptivo de la obra.',
    obra_ubicacion: '3-80 caracteres. Ubicación geográfica completa.',
    obra_periodo: '1-10 caracteres (ej: "2 meses", "60 días").',
    obra_numero_contrato: '1-20 caracteres. Número de contrato alfanumérico.',
    obra_mediciones: '1-45 chars. Mediciones técnicas.',
    obra_valuaciones: '1-100 chars. Valuaciones monetarias.',
    obra_modificaciones: '1-100 chars. Modificaciones contractuales.',
    obra_fecha: 'Formato: YYYY-MM-DD.',

    // Maquinaria
    maquinaria_nombre: '3-50 caracteres. Nombre de la maquinaria.',

    // Inspecciones
    inspeccion_fecha: 'Formato: YYYY-MM-DD.',
    inspeccion_observaciones: '5-255 caracteres. Observaciones técnicas.',

    // Evidencias
    evidencia_nombre_archivo: 'Archivo de imagen válido (jpg, png, etc). Máx 100 chars.',
    evidencia_url: 'Ruta relativa válida (ej: uploads/evidencias/abc123.jpg).',
    evidencia_etapa: 'Debe ser: antes, durante o despues.',

    // Contrataciones
    contratacion_numero: '1-20 chars. Número de contrato.',
    contratacion_rif: 'RIF empresa (ej: J-12345678-9).',
    contratacion_monto: 'Solo números y punto decimal (ej: 50000.00).',
    contratacion_fecha: 'Formato: YYYY-MM-DD.',
    contratacion_texto: '1-500 chars. Descripción u observaciones.',

    // Genéricos
    requerido: 'Este campo es obligatorio.',
    solo_numeros: 'Solo números permitidos.',
    solo_letras: 'Solo letras y espacios.',
    longitud_min: (min) => `Mínimo ${min} caracteres.`,
    longitud_max: (max) => `Máximo ${max} caracteres.`
  };

  // ============================================================
  // CATÁLOGOS DE OPCIONES VÁLIDAS (Validación de selects)
  // ============================================================
  const CATALOGOS = {
    cargos_empleado: ['Gerente', 'Inspector', 'Asistente', 'Proyectista', 'Recepcionista', 'Ingeniero', 'Coordinador', 'Operador'],
    roles_usuario: ['Super Usuario', 'Administrador', 'Gerente', 'Inspector', 'Usuario', 'Comunidad'],
    tipos_solicitante: ['Comunidad', 'Institucion', 'Particular'],
    estatus_solicitud: ['Pendiente', 'En Proceso', 'Completada', 'Procesada'],
    municipios: ['Iribarren', 'Palavecino', 'Jiménez', 'Morán', 'Crespo', 'Urdaneta', 'Simón Planas', 'Andrés Eloy Blanco', 'Torres'],
    tipos_problematica: ['Servicios Básicos (Agua, Luz, Gas)', 'Infraestructura y Vialidad', 'Salud y Asistencia Médica', 'Educación y Deporte', 'Seguridad Ciudadana', 'Vivienda', 'Otros'],
    tipos_maquinaria: ['Pesada', 'Liviana', 'Herramienta', 'Vehículo'],
    tipos_inspeccion: ['Inicial', 'Intermedia', 'Final', 'Extraordinaria'],
    etapas_evidencia: ['antes', 'durante', 'despues'],
    tipos_contrato: ['Contrato de Obra', 'Contrato de Servicio', 'Contrato de Bienes'],
    modalidades: ['Concurso Abierto', 'Concurso Cerrado', 'Consulta de Precios', 'Contratación Directa'],
    objetos: ['Ejecución de Obras', 'Prestación de Servicios', 'Suministro de Bienes'],
    monedas: ['BS', 'USD', 'EUR'],
    metricas: ['m2', 'm3', 'ml', 'unidades', 'kg', 'lt']
  };

  // ============================================================
  // UTILIDADES DE DOM
  // ============================================================
  function getOrCreateHelp(input) {
    let help = input.parentElement.querySelector('.invalid-feedback-js');
    if (!help) {
      help = document.createElement('span');
      help.className = 'invalid-feedback invalid-feedback-js';
      help.style.display = 'none';
      help.style.color = COLOR_ERROR;
      help.style.fontSize = '0.78rem';
      help.style.marginTop = '0.25rem';
      input.parentElement.appendChild(help);
    }
    return help;
  }

  function getOrCreateHint(input) {
    let hint = input.parentElement.querySelector('.form-hint-invilara');
    if (!hint) {
      hint = document.createElement('small');
      hint.className = 'form-hint-invilara d-block mt-1';
      hint.style.color = COLOR_CORPORATIVO;
      hint.style.fontWeight = '500';
      hint.style.fontSize = '0.78rem';
      input.parentElement.appendChild(hint);
    }
    return hint;
  }

  function setInputState(input, isValid, message) {
    const help = getOrCreateHelp(input);
    if (isValid === null) {
      input.classList.remove('is-valid', 'is-invalid');
      help.style.display = 'none';
      help.textContent = '';
    } else if (isValid) {
      input.classList.remove('is-invalid');
      input.classList.add('is-valid');
      help.style.display = 'none';
      help.textContent = '';
    } else {
      input.classList.remove('is-valid');
      input.classList.add('is-invalid');
      help.textContent = message;
      help.style.display = 'block';
    }
  }

  // ============================================================
  // VALIDADORES POR TIPO DE CAMPO
  // ============================================================
  const Validadores = {
    // Texto con Regex
    validarTexto: function (input, regex, mensaje) {
      const valor = (input.value || '').trim();
      if (!valor) {
        setInputState(input, null);
        return true;
      }
      const ok = regex.test(valor);
      setInputState(input, ok, mensaje || 'Formato inválido.');
      return ok;
    },

    // Número entero con rango
    validarEntero: function (input, min, max) {
      const valor = (input.value || '').trim();
      if (!valor) {
        setInputState(input, null);
        return true;
      }
      const num = Number(valor);
      const ok = Number.isInteger(num) && num >= min && num <= max;
      const msg = `Debe ser un número entero entre ${min} y ${max}.`;
      setInputState(input, ok, msg);
      return ok;
    },

    // Número decimal (monto)
    validarDecimal: function (input, maxDecimals = 2) {
      const valor = (input.value || '').trim();
      if (!valor) {
        setInputState(input, null);
        return true;
      }
      const regex = new RegExp(`^\\d+(\\.\\d{1,${maxDecimals}})?$`);
      const ok = regex.test(valor);
      setInputState(input, ok, `Número decimal válido (máx. ${maxDecimals} decimales).`);
      return ok;
    },

    // Fecha ISO
    validarFecha: function (input, minDate = null, maxDate = null) {
      const valor = input.value;
      if (!valor) {
        setInputState(input, null);
        return true;
      }
      const fecha = new Date(valor);
      let ok = !isNaN(fecha.getTime());
      if (ok && minDate) ok = fecha >= new Date(minDate);
      if (ok && maxDate) ok = fecha <= new Date(maxDate);
      setInputState(input, ok, 'Fecha inválida. Formato: YYYY-MM-DD.');
      return ok;
    },

    // Select con catálogo
    validarSelectCatalogo: function (select, catalogo) {
      const valor = (select.value || '').trim();
      if (!valor || valor === '0') {
        setInputState(select, false, 'Debe seleccionar una opción válida.');
        return false;
      }
      const ok = catalogo.includes(valor);
      setInputState(select, ok, ok ? '' : 'Opción no válida en el catálogo.');
      return ok;
    },

    // Select genérico (requerido)
    validarSelectRequerido: function (select) {
      const valor = (select.value || '').trim();
      const ok = valor && valor !== '0';
      setInputState(select, ok, 'Debe seleccionar una opción.');
      return ok;
    },

    // Email
    validarEmail: function (input) {
      return this.validarTexto(input, REGEX.email, MENSAJES.usuario_correo);
    },

    // Teléfono Venezuela
    validarTelefonoVE: function (input) {
      return this.validarTexto(input, REGEX.telefono_ve, MENSAJES.solicitud_telefono);
    },

    // Cédula Venezuela
    validarCedulaVE: function (input) {
      return this.validarTexto(input, REGEX.cedula_ve, MENSAJES.solicitud_cedula);
    },

    // RIF Venezuela
    validarRIFVE: function (input) {
      return this.validarTexto(input, REGEX.rif_ve, MENSAJES.empresa_rif);
    },

    // Validación asíncrona de select (existencia en BD)
    validarSelectAsync: function (select, endpoint, paramName) {
      const help = getOrCreateHelp(select);
      const valor = (select.value || '').trim();

      if (!valor || valor === '0') {
        setInputState(select, false, 'Debe seleccionar una opción.');
        return Promise.resolve(false);
      }

      // Mostrar estado de carga
      select.classList.add('is-validating');
      help.textContent = 'Verificando...';
      help.style.color = COLOR_CORPORATIVO;
      help.style.display = 'block';

      return fetch(`${endpoint}?${paramName}=${encodeURIComponent(valor)}`)
        .then(r => r.json())
        .then(data => {
          select.classList.remove('is-validating');
          if (data && data.valido) {
            setInputState(select, true);
            return true;
          }
          setInputState(select, false, data.mensaje || 'Registro no encontrado o inactivo.');
          return false;
        })
        .catch(() => {
          select.classList.remove('is-validating');
          setInputState(select, false, 'Error al verificar. Intente nuevamente.');
          return false;
        });
    }
  };

  // ============================================================
  // INICIALIZACIÓN AUTOMÁTICA DE FORMULARIOS
  // ============================================================
  function initFormulario(form) {
    if (!form) return;

    // 1. Placeholders dorados (Ley de Hick) - ya en HTML, pero reforzamos
    form.querySelectorAll('input[placeholder], textarea[placeholder], select[placeholder]').forEach(el => {
      el.style.setProperty('--placeholder-color', COLOR_CORPORATIVO);
    });

    // 2. Inputs de texto con regex según name/id
    const MAPA_REGEX = {
      // Empleados
      'nombre_empleado': REGEX.empleado_nombre,
      'gerencia_asignada': REGEX.empleado_gerencia,
      'cedula_empleado': REGEX.empleado_cedula,
      'telefono': REGEX.empleado_telefono,
      'correo': REGEX.empleado_correo,
      'fecha_ingreso': REGEX.empleado_fecha,

      // Usuarios
      'nombre': REGEX.usuario_nombre,
      'cedula_usuario': REGEX.usuario_cedula,
      'pass_user': REGEX.usuario_password,

      // Solicitudes
      'com_cedula': REGEX.solicitud_cedula,
      'inst_director_cedula': REGEX.solicitud_cedula,
      'part_cedula': REGEX.solicitud_cedula,
      'com_telefono': REGEX.solicitud_telefono,
      'inst_telefono': REGEX.solicitud_telefono,
      'part_telefono': REGEX.solicitud_telefono,
      'com_correo': REGEX.solicitud_correo,
      'inst_correo': REGEX.solicitud_correo,
      'part_correo': REGEX.solicitud_correo,
      'com_nombre': REGEX.solicitud_texto,
      'inst_nombre': REGEX.solicitud_texto,
      'inst_direccion': REGEX.solicitud_texto,
      'inst_director_nombre': REGEX.solicitud_texto,
      'part_nombre': REGEX.solicitud_texto,
      'part_apellido': REGEX.solicitud_texto,
      'com_ambito': REGEX.solicitud_texto,
      'com_sector': REGEX.solicitud_texto,
      'problematica': REGEX.solicitud_problematica,

      // Empresas
      'rif': REGEX.empresa_rif,
      'nombre_empresa': REGEX.empresa_nombre,
      'telefono': REGEX.empresa_telefono,
      'domicilio_fiscal': REGEX.empresa_direccion,

      // Proyectos
      'Codigo_p': REGEX.proyecto_codigo,
      'observaciones': REGEX.proyecto_texto,
      'estimacion_p': REGEX.proyecto_estimacion,

      // Obras
      'titulo_obra': REGEX.obra_titulo,
      'ubicacion_obra': REGEX.obra_ubicacion,
      'periodo_ejecucion': REGEX.obra_periodo,
      'numero_contrato': REGEX.obra_numero_contrato,
      'mediciones_obra': REGEX.obra_mediciones,
      'valuaciones': REGEX.obra_valuaciones,
      'modificaciones_contrato': REGEX.obra_modificaciones,
      'fecha_inicio': REGEX.obra_fecha,
      'fecha_fin': REGEX.obra_fecha,

      // Maquinaria
      'nombre_maquinaria': REGEX.maquinaria_nombre,

      // Inspecciones
      'fecha_inspeccion': REGEX.inspeccion_fecha,
      'observaciones': REGEX.inspeccion_observaciones,

      // Contrataciones
      'numero_contrato': REGEX.contratacion_numero,
      'empresa_rif': REGEX.contratacion_rif,
      'monto': REGEX.contratacion_monto,
      'fecha_inicio_procedimiento': REGEX.contratacion_fecha,
      'fecha_adjudicacion': REGEX.contratacion_fecha,
      'fecha_registro': REGEX.contratacion_fecha,
      'descripcion': REGEX.contratacion_texto,
      'observacion': REGEX.contratacion_texto
    };

    // Aplicar validación en tiempo real a inputs mapeados
    Object.entries(MAPA_REGEX).forEach(([name, regex]) => {
      const input = form.querySelector(`[name="${name}"]`);
      if (input) {
        const msg = MENSAJES[name] || 'Formato inválido.';
        const hint = getOrCreateHint(input);
        hint.textContent = input.placeholder ? `Ej. ${input.placeholder.replace(/^Ej\.\s*/i, '')}` : msg;

        input.addEventListener('input', () => Validadores.validarTexto(input, regex, msg));
        input.addEventListener('blur', () => Validadores.validarTexto(input, regex, msg));
      }
    });

    // 3. Selects con catálogos
    const MAPA_CATALOGOS = {
      'cargo': CATALOGOS.cargos_empleado,
      'rol': CATALOGOS.roles_usuario,
      'tipo_solicitud': CATALOGOS.tipos_solicitante,
      'estatus': CATALOGOS.estatus_solicitud,
      'com_municipio': CATALOGOS.municipios,
      'inst_municipio': CATALOGOS.municipios,
      'part_municipio': CATALOGOS.municipios,
      'tipo_problematica': CATALOGOS.tipos_problematica,
      'tipo_maquinaria': CATALOGOS.tipos_maquinaria,
      'tipo_inspeccion': CATALOGOS.tipos_inspeccion,
      'tipo_contrato': CATALOGOS.tipos_contrato,
      'modalidad': CATALOGOS.modalidades,
      'objeto': CATALOGOS.objetos,
      'moneda_p': CATALOGOS.monedas,
      'moneda_select': CATALOGOS.monedas,
      'computos_metrica_0': CATALOGOS.metricas
    };

    Object.entries(MAPA_CATALOGOS).forEach(([name, catalogo]) => {
      const select = form.querySelector(`[name="${name}"]`);
      if (select) {
        const hint = getOrCreateHint(select);
        hint.textContent = 'Seleccione una opción válida del catálogo.';

        select.addEventListener('change', () => Validadores.validarSelectCatalogo(select, catalogo));
        // Validar al inicio
        Validadores.validarSelectCatalogo(select, catalogo);
      }
    });

    // 4. Selects genéricos requeridos
    form.querySelectorAll('select[required]:not([name="cargo"]):not([name="rol"]):not([name="tipo_solicitud"]):not([name="estatus"]):not([name="com_municipio"]):not([name="inst_municipio"]):not([name="part_municipio"]):not([name="tipo_problematica"]):not([name="tipo_maquinaria"]):not([name="tipo_inspeccion"]):not([name="tipo_contrato"]):not([name="modalidad"]):not([name="objeto"]):not([name="moneda_p"]):not([name="moneda_select"])').forEach(select => {
      const hint = getOrCreateHint(select);
      hint.textContent = 'Seleccione una opción.';
      select.addEventListener('change', () => Validadores.validarSelectRequerido(select));
    });

    // 5. Validación de fechas con comparación
    const fechaInicio = form.querySelector('[name="fecha_inicio"], [name="fecha_inicio_procedimiento"], [name="fecha_ingreso"]');
    const fechaFin = form.querySelector('[name="fecha_fin"], [name="fecha_adjudicacion"]');
    if (fechaInicio && fechaFin) {
      fechaInicio.addEventListener('change', () => {
        Validadores.validarFecha(fechaInicio);
        Validadores.validarFecha(fechaFin, fechaInicio.value);
      });
      fechaFin.addEventListener('change', () => {
        Validadores.validarFecha(fechaFin, fechaInicio.value);
        Validadores.validarFecha(fechaInicio, null, fechaFin.value);
      });
    } else if (fechaInicio) {
      fechaInicio.addEventListener('change', () => Validadores.validarFecha(fechaInicio));
    } else if (fechaFin) {
      fechaFin.addEventListener('change', () => Validadores.validarFecha(fechaFin));
    }

    // 6. Números enteros (porcentaje, certificaciones, etc.)
    form.querySelectorAll('input[type="number"][min][max]').forEach(input => {
      const min = parseInt(input.getAttribute('min')) || 0;
      const max = parseInt(input.getAttribute('max')) || 100;
      const hint = getOrCreateHint(input);
      hint.textContent = `Número entero entre ${min} y ${max}.`;
      input.addEventListener('input', () => Validadores.validarEntero(input, min, max));
      input.addEventListener('blur', () => Validadores.validarEntero(input, min, max));
    });

    // 7. Prevenir envío si hay errores
    form.addEventListener('submit', function (e) {
      const invalidos = form.querySelectorAll('.is-invalid');
      if (invalidos.length > 0) {
        e.preventDefault();
        e.stopPropagation();
        form.classList.add('was-validated');
        invalidos[0].focus();
        if (typeof Swal !== 'undefined') {
          Swal.fire({
            icon: 'error',
            title: 'Validación fallida',
            text: 'Corrija los campos marcados en rojo antes de enviar.',
            confirmButtonColor: COLOR_ERROR
          });
        }
        return false;
      }
    });

    // 8. Integración con ValidacionesComunes si existe
    if (window.ValidacionesComunes) {
      ValidacionesComunes.initSelects(form);
      ValidacionesComunes.initBotonesSubmit(form, { textoGuardando: 'Guardando...' });
    }
  }

  // ============================================================
  // API PÚBLICA
  // ============================================================
  window.ValidacionesRegex = {
    REGEX,
    MENSAJES,
    CATALOGOS,
    Validadores,
    initFormulario,
    setInputState,
    getOrCreateHint,
    getOrCreateHelp,
    COLOR_CORPORATIVO,
    COLOR_ERROR,
    COLOR_EXITO
  };

  // Auto-inicializar formularios con clase .needs-validation
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('form.needs-validation, form[id^="form"]').forEach(function (form) {
      if (!form.dataset.validacionesRegexInited) {
        form.dataset.validacionesRegexInited = 'true';
        initFormulario(form);
      }
    });
  });

})();