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

  if (window.ValidacionesRegex) return;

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
    empleado_cedula: /^(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})$/,
    empleado_telefono: /^\d{10,11}$/,
    empleado_correo: /^[\w._%+\-]+@[\w.\-]+\.[a-zA-Z]{2,}$/,
    empleado_fecha: /^\d{4}-\d{2}-\d{2}$/,

    // --- Usuarios (model_usuarios.py) ---
    usuario_nombre: /^[\w\s\.\-áéíóúÁÉÍÓÚñÑ]{3,50}$/,
    usuario_correo: /^[^@\s]+@[^@\s]+\.[^@\s]+$/,
    usuario_cedula: /^(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})$/,
    usuario_password: /^(?=.*[A-Za-zÁÉÍÓÚáéíóúÑñ])(?=.*[^A-Za-z0-9ÁÉÍÓÚáéíóúÑñ]).{8,12}$/,

    // --- Solicitudes (model_solicitudes.py) ---
    solicitud_cedula: /^(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})$/,
    solicitud_telefono: /^(0414|0424|0412|0416|0426|0251)-?\d{7}$/,
    solicitud_correo: /^[\w._%+\-]+@[\w.\-]+\.[a-zA-Z]{2,}$/,
    solicitud_texto: /^[\w\s\.,\-áéíóúÁÉÍÓÚñÑ]{2,100}$/,
    solicitud_problematica: /^[\w\s\.,\!\?\-\[\]\(\)áéíóúÁÉÍÓÚñÑ]{15,500}$/,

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

    // --- Informe de Avance (model_informe_avance.py) ---
    informe_observaciones: /^[\w\s\.,\!\?\-\(\)\/:;áéíóúÁÉÍÓÚñÑ]{0,2000}$/,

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
    cedula_ve: /^(?:[0-9]{7,8}|[0-9]{1,2}\.[0-9]{3}\.[0-9]{3})$/
  };

  // ============================================================
  // MENSAJES DE AYUDA (Ley de Hick - Placeholders dorados)
  // ============================================================
  const MENSAJES = {
    // Empleados
    empleado_nombre: 'Solo letras y espacios, mínimo 3, máximo 45 caracteres.',
    empleado_gerencia: 'Solo letras y espacios, mínimo 5, máximo 45 caracteres.',
    empleado_cedula: 'Ingresa 7 u 8 dígitos; los puntos se agregan automáticamente.',
    empleado_telefono: '10 u 11 dígitos (ej: 04141234567).',
    empleado_correo: 'Formato: usuario@dominio.com',
    empleado_fecha: 'Formato: YYYY-MM-DD.',

    // Usuarios
    usuario_nombre: '3-50 caracteres (letras, números, espacios, . - _).',
    usuario_correo: 'Correo electrónico válido (ej: user@invilara.gob.ve).',
    usuario_cedula: 'Ingresa 7 u 8 dígitos; los puntos se agregan automáticamente.',
    usuario_password: 'Mín. 8, máx. 12 chars. Una letra y un símbolo obligatorios.',

    // Solicitudes
    solicitud_cedula: 'Ingresa 7 u 8 dígitos; los puntos se agregan automáticamente.',
    solicitud_telefono: 'Formato: 04121234567 o 0412-1234567.',
    solicitud_correo: 'Correo electrónico válido.',
    solicitud_texto: '2-100 caracteres (letras, números, espacios, . , -).',
    solicitud_problematica: 'Entre 15 y 500 caracteres; se permiten corchetes y paréntesis.',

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
    let help = input._validacionHelp;
    if (!help) {
      help = document.createElement('span');
      help.className = 'invalid-feedback invalid-feedback-js';
      help.style.display = 'none';
      help.style.color = COLOR_ERROR;
      help.style.fontSize = '0.78rem';
      help.style.marginTop = '0.25rem';
      input._validacionHelp = help;
    }
    if (help.parentElement !== input.parentElement) input.parentElement.appendChild(help);
    return help;
  }

  function getOrCreateHint(input) {
    let hint = input._validacionHint;
    if (!hint) {
      hint = document.createElement('small');
      hint.className = 'form-hint-invilara mt-1';
      hint.style.color = COLOR_CORPORATIVO;
      hint.style.fontWeight = '500';
      hint.style.fontSize = '0.78rem';
      hint.style.display = 'block';
      input._validacionHint = hint;
    }
    if (hint.parentElement !== input.parentElement) input.parentElement.appendChild(hint);
    return hint;
  }

  function obtenerEtiqueta(input) {
    if (input.labels && input.labels.length) return input.labels[0];

    let field = input.parentElement;
    while (field && field.tagName !== 'FORM') {
      if (field.matches('.form-group, .mb-3, [class*="col-"]')) {
        const controles = Array.from(field.querySelectorAll('input, textarea, select')).filter(function (control) {
          return !control.matches('input[type="hidden"], input[type="button"], input[type="submit"], input[type="reset"]');
        });
        if (controles.length === 1) {
          const label = field.querySelector('label');
          if (label) return label;
        }
      }
      field = field.parentElement;
    }
    return null;
  }

  function agregarGuiaCampo(input) {
    if (input.tagName !== 'INPUT' && input.tagName !== 'TEXTAREA') return;
    if (input.type === 'hidden' || input.type === 'password' || input.readOnly) return;

    const label = obtenerEtiqueta(input);
    if (!label) return;
    const textoEtiqueta = label.textContent.replace(/[✓!]/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
    if (!textoEtiqueta) return;

    if (input.type === 'date') {
      if (!input.title) input.title = 'Seleccione ' + textoEtiqueta + '.';
      return;
    }

    if (!input.placeholder) {
      const accion = input.type === 'search' ? 'Buscar' : input.tagName === 'TEXTAREA' ? 'Describa' : 'Ingrese';
      input.placeholder = accion + ' ' + textoEtiqueta;
    }
    input.style.setProperty('--placeholder-color', COLOR_CORPORATIVO);
  }

  function getOrCreateStatusIcon(input) {
    const label = obtenerEtiqueta(input);
    if (!label) return null;

    let icon = label.querySelector('.validacion-estado');
    if (!icon) {
      icon = document.createElement('span');
      icon.className = 'validacion-estado ms-2';
      icon.setAttribute('aria-hidden', 'true');
      icon.style.fontWeight = '700';
      label.appendChild(icon);
    }
    return icon;
  }

  function setStatusIcon(input, isValid) {
    const icon = getOrCreateStatusIcon(input);
    if (!icon) return;

    if (isValid === null) {
      icon.textContent = '';
      icon.style.display = 'none';
      icon.removeAttribute('title');
      return;
    }

    icon.textContent = isValid ? '✓' : '!';
    icon.style.color = isValid ? COLOR_EXITO : COLOR_ERROR;
    icon.style.display = 'inline';
    icon.title = isValid ? 'Formato correcto' : 'Revise este campo';
  }

  function setInputState(input, isValid, message) {
    const help = getOrCreateHelp(input);
    const hint = input._validacionHint;
    setStatusIcon(input, isValid);
    if (isValid === null) {
      input.classList.remove('is-valid', 'is-invalid');
      help.style.display = 'none';
      help.textContent = '';
      if (hint) hint.style.display = 'block';
    } else if (isValid) {
      input.classList.remove('is-invalid');
      input.classList.add('is-valid');
      help.classList.remove('invalid-feedback');
      help.classList.add('valid-feedback');
      help.style.color = COLOR_EXITO;
      help.textContent = 'Formato correcto.';
      help.style.display = 'block';
      if (hint) hint.style.display = 'none';
    } else {
      input.classList.remove('is-valid');
      input.classList.add('is-invalid');
      help.classList.remove('valid-feedback');
      help.classList.add('invalid-feedback');
      help.style.color = COLOR_ERROR;
      help.textContent = message;
      help.style.display = 'block';
      if (hint) hint.style.display = 'none';
    }
  }

  function normalizarTexto(input) {
    if (!input || input.readOnly || input.type === 'password' || input.type === 'hidden') return;
    if (!/^(text|search|email|tel|url)$/.test(input.type || '')) return;

    const valor = input.value;
    const admiteCursor = /^(text|search|tel|url)$/.test(input.type || '');
    const cursor = admiteCursor && typeof input.selectionStart === 'number' ? input.selectionStart : null;
    const textoNormalizado = valor.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    if (valor === textoNormalizado) return;

    input.value = textoNormalizado;
    if (cursor !== null && typeof input.setSelectionRange === 'function') {
      const cursorNormalizado = valor.slice(0, cursor).normalize('NFD').replace(/[\u0300-\u036f]/g, '').length;
      input.setSelectionRange(cursorNormalizado, cursorNormalizado);
    }
  }

  function normalizarTextoArea(textarea) {
    const valor = textarea.value;
    const cursor = typeof textarea.selectionStart === 'number' ? textarea.selectionStart : null;
    const textoNormalizado = valor.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    if (valor === textoNormalizado) return;

    textarea.value = textoNormalizado;
    if (cursor !== null) {
      const cursorNormalizado = valor.slice(0, cursor).normalize('NFD').replace(/[\u0300-\u036f]/g, '').length;
      textarea.setSelectionRange(cursorNormalizado, cursorNormalizado);
    }
  }

  function tieneTildes(valor) {
    const textoNormalizado = (valor || '').normalize('NFD');
    return /[\u0300-\u036f]/.test(textoNormalizado);
  }

  function iniciarVerificacion(select) {
    select._validacionRequestId = (select._validacionRequestId || 0) + 1;
    return select._validacionRequestId;
  }

  function esVerificacionActual(select, requestId, valor) {
    return select._validacionRequestId === requestId && select.value.trim() === valor;
  }

  function obtenerMensajeNativo(control) {
    const validity = control.validity;
    if (validity.valueMissing) return 'Este campo es obligatorio.';
    if (validity.typeMismatch) {
      if (control.type === 'email') return 'Ingrese un correo electronico valido.';
      if (control.type === 'url') return 'Ingrese una URL valida.';
      return 'El valor ingresado no tiene un formato valido.';
    }
    if (validity.patternMismatch) {
      return control.title || 'El formato ingresado no es valido.';
    }
    if (validity.tooShort) return 'Ingrese al menos ' + control.minLength + ' caracteres.';
    if (validity.tooLong) return 'No exceda ' + control.maxLength + ' caracteres.';
    if (validity.rangeUnderflow) return 'El valor minimo permitido es ' + control.min + '.';
    if (validity.rangeOverflow) return 'El valor maximo permitido es ' + control.max + '.';
    if (validity.stepMismatch) return 'Ingrese un valor permitido para este campo.';
    if (validity.badInput) return 'Ingrese un valor valido.';
    if (validity.customError) return control.validationMessage || 'El valor ingresado no es valido.';
    return 'El valor ingresado no es valido.';
  }

  function controlEstaVisible(control) {
    let elemento = control;
    while (elemento && elemento !== document.body) {
      if (elemento.hidden) return false;
      const estilo = window.getComputedStyle(elemento);
      if (estilo.display === 'none' || estilo.visibility === 'hidden') return false;
      elemento = elemento.parentElement;
    }
    return true;
  }

  function validarRangoFecha(control) {
    if (control.type !== 'date' || !control.name || !control.value) return true;

    let nombreRelacionado = '';
    const esFechaInicial = /_desde$/.test(control.name);
    if (esFechaInicial) nombreRelacionado = control.name.replace(/_desde$/, '_hasta');
    else if (/_hasta$/.test(control.name)) nombreRelacionado = control.name.replace(/_hasta$/, '_desde');
    if (!nombreRelacionado) return true;

    const fechaRelacionada = Array.from(control.form.elements).find(function (elemento) {
      return elemento.name === nombreRelacionado && elemento.type === 'date' && !elemento.disabled;
    });
    if (!fechaRelacionada || !fechaRelacionada.value) return true;

    const invalido = esFechaInicial
      ? control.value > fechaRelacionada.value
      : control.value < fechaRelacionada.value;
    if (!invalido) return true;

    setInputState(
      control,
      false,
      esFechaInicial
        ? 'La fecha desde no puede ser posterior a la fecha hasta.'
        : 'La fecha hasta no puede ser anterior a la fecha desde.'
    );
    return false;
  }

  function validarControl(control, mostrarVacio) {
    if (!control || control.disabled) return true;
    if (control.type !== 'hidden' && !controlEstaVisible(control)) {
      setInputState(control, null);
      return true;
    }

    if (control.tagName === 'INPUT') normalizarTexto(control);
    if (control.tagName === 'TEXTAREA') normalizarTextoArea(control);

    if (control.matches('select[data-validar-endpoint], select[data-validar-url-template]')) {
      if (control.classList.contains('is-validating')) {
        setInputState(control, false, 'Espere a que finalice la verificacion.');
        return false;
      }
      if (control.classList.contains('is-invalid')) return false;
    }

    const esOcultoOReadonly = control.type === 'hidden' || control.readOnly;
    if (control.required && esOcultoOReadonly && !(control.value || '').trim()) {
      setInputState(control, false, 'Este campo es obligatorio.');
      return false;
    }

    if (control.type === 'password' && tieneTildes(control.value)) {
      setInputState(control, false, 'La contrasena no debe contener tildes.');
      return false;
    }

    const validaRegla = typeof control._validarCampo !== 'function' || control._validarCampo();
    if (!validaRegla) return false;

    if (!validarRangoFecha(control)) return false;

    if (!control.validity.valid) {
      setInputState(control, false, obtenerMensajeNativo(control));
      return false;
    }

    const esRadio = control.matches('input[type="radio"]');
    const grupoRadioSeleccionado = esRadio && control.name && control.form && Array.from(
      control.form.querySelectorAll('input[type="radio"]')
    ).some(function (radio) {
      return radio.name === control.name && radio.checked;
    });
    if (esRadio && !control.checked && grupoRadioSeleccionado) {
      setInputState(control, null);
      return true;
    }

    const esInputMarcable = control.matches('input[type="checkbox"], input[type="radio"]');
    const tieneValor = esInputMarcable
      ? control.checked
      : control.type === 'file'
        ? control.files.length > 0
        : control.value.trim() !== '';

    if (!tieneValor && !control.required) {
      setInputState(control, null);
      return true;
    }

    if (mostrarVacio || tieneValor) setInputState(control, true, 'Formato correcto.');
    return true;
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
      if (!valor) {
        setInputState(select, select.required ? false : null, 'Debe seleccionar una opción válida.');
        return !select.required;
      }
      if (valor === '0') {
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
      const requestId = iniciarVerificacion(select);

      if (!valor || valor === '0') {
        select.classList.remove('is-validating');
        setInputState(select, false, 'Debe seleccionar una opción.');
        return Promise.resolve(false);
      }

      // Mostrar estado de carga
      select.classList.add('is-validating');
      help.textContent = 'Verificando...';
      help.style.color = COLOR_CORPORATIVO;
      help.style.display = 'block';

      return fetch(`${endpoint}?${paramName}=${encodeURIComponent(valor)}`)
        .then(function (response) {
          if (!response.ok) throw new Error('No se pudo validar la opcion seleccionada.');
          return response.json();
        })
        .then(data => {
          if (!esVerificacionActual(select, requestId, valor)) return false;
          select.classList.remove('is-validating');
          const ok = !!data && (
            data.valido === true || data.existe === true || data.activo === true ||
            data.valido === 1 || data.existe === 1 || data.activo === 1
          );
          if (ok) {
            setInputState(select, true);
            return true;
          }
          setInputState(select, false, (data && (data.mensaje || data.message)) || 'Registro no encontrado o inactivo.');
          return false;
        })
        .catch(() => {
          if (!esVerificacionActual(select, requestId, valor)) return false;
          select.classList.remove('is-validating');
          setInputState(select, false, 'Error al verificar. Intente nuevamente.');
          return false;
        });
    },

    // Validación asíncrona de existencia en BD para selects marcados con
    // data-validar-endpoint (query ?param=valor) o data-validar-url-template
    // (ruta con :value). Se dispara en cada change (control de concurrencia).
    initSelectAsync: function (form) {
      if (!form) return;
      const selects = form.querySelectorAll('select[data-validar-endpoint], select[data-validar-url-template]');
      selects.forEach(function (select) {
        if (select.dataset.asyncInited === 'true') return;
        select.dataset.asyncInited = 'true';

        const endpoint = select.getAttribute('data-validar-endpoint') || '';
        const param = select.getAttribute('data-param') || 'id';
        const urlTpl = select.getAttribute('data-validar-url-template') || '';

        function construirUrl(valor) {
          if (urlTpl) return urlTpl.replace(':value', encodeURIComponent(valor));
          const sep = endpoint.indexOf('?') === -1 ? '?' : '&';
          return endpoint + sep + param + '=' + encodeURIComponent(valor);
        }

        function validar() {
          const valor = (select.value || '').trim();
          const requestId = iniciarVerificacion(select);
          if (!valor || valor === '0') {
            select.classList.remove('is-validating');
            setInputState(select, false, 'Debe seleccionar una opción.');
            return Promise.resolve(false);
          }
          select.classList.add('is-validating');
          const help = getOrCreateHelp(select);
          help.textContent = 'Verificando...';
          help.style.color = COLOR_CORPORATIVO;
          help.style.display = 'block';

          return fetch(construirUrl(valor), { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (response) {
              if (!response.ok) throw new Error('No se pudo validar la opcion seleccionada.');
              return response.json();
            })
            .then(data => {
              if (!esVerificacionActual(select, requestId, valor)) return false;
              select.classList.remove('is-validating');
              const ok = !!data && (
                data.valido === true || data.existe === true || data.activo === true ||
                data.valido === 1 || data.existe === 1 || data.activo === 1
              );
              if (ok) {
                setInputState(select, true);
                return true;
              }
              setInputState(select, false, (data && (data.mensaje || data.message)) || 'Registro no encontrado o inactivo.');
              return false;
            })
            .catch(() => {
              if (!esVerificacionActual(select, requestId, valor)) return false;
              select.classList.remove('is-validating');
              setInputState(select, false, 'Error al verificar. Intente nuevamente.');
              return false;
            });
        }

        select.addEventListener('change', validar);
      });
    }
  };

  // ============================================================
  // INICIALIZACIÓN AUTOMÁTICA DE FORMULARIOS
  // ============================================================
  function initFormulario(form) {
    if (!form) return;
    // Evita inicializar dos veces el mismo formulario (auto-init + init explícito).
    if (form.dataset.validacionesRegexDone === 'true') return;
    form.dataset.validacionesRegexDone = 'true';
    form.noValidate = true;

    const obtenerControlesValidables = function () {
      return Array.from(form.querySelectorAll('input, textarea, select')).filter(function (control) {
        return !control.matches('input[type="button"], input[type="submit"], input[type="reset"]');
      });
    };

    obtenerControlesValidables().forEach(agregarGuiaCampo);

    form.addEventListener('input', function (event) {
      const control = event.target;
      if (control && control.tagName === 'INPUT') normalizarTexto(control);
      if (control && control.tagName === 'TEXTAREA') normalizarTextoArea(control);
    }, true);
    form.addEventListener('focusin', function (event) {
      const control = event.target;
      if (control && control.form === form) agregarGuiaCampo(control);
    }, true);
    form.addEventListener('focusout', function (event) {
      const control = event.target;
      if (control && control.tagName === 'INPUT') normalizarTexto(control);
      if (control && control.tagName === 'TEXTAREA') normalizarTextoArea(control);
    }, true);

    const validarEvento = function (event, mostrarVacio) {
      const control = event.target;
      if (
        control &&
        control.form === form &&
        control.matches('input, textarea, select') &&
        !control.matches('input[type="button"], input[type="submit"], input[type="reset"]')
      ) {
        if (control.matches('input[type="radio"][name]')) {
          form.querySelectorAll('input[type="radio"]').forEach(function (radio) {
            if (radio.name === control.name) validarControl(radio, mostrarVacio);
          });
        } else {
          validarControl(control, mostrarVacio);
        }
      }
    };

    form.addEventListener('input', function (event) {
      validarEvento(event, false);
    });
    form.addEventListener('change', function (event) {
      validarEvento(event, false);
    });
    form.addEventListener('focusout', function (event) {
      validarEvento(event, true);
    });

    // 1. Placeholders dorados (Ley de Hick) - ya en HTML, pero reforzamos
    form.querySelectorAll('input[placeholder], textarea[placeholder], select[placeholder]').forEach(el => {
      el.style.setProperty('--placeholder-color', COLOR_CORPORATIVO);
    });

    // 2. Inputs de texto con regex según name/id
    //    Se usa un arreglo (no objeto) para permitir varias reglas con el mismo
    //    name (p. ej. "telefono" u "observaciones" en módulos distintos) y
    //    seleccionar la regla correcta según el maxlength del input.
    const REGLAS = [
      // Empleados
      { name: 'nombre_empleado', regex: REGEX.empleado_nombre },
      { name: 'gerencia_asignada', regex: REGEX.empleado_gerencia },
      { name: 'cedula_empleado', regex: REGEX.empleado_cedula },
      { name: 'telefono', regex: REGEX.empleado_telefono, maxlength: 11 },
      { name: 'correo', regex: REGEX.empleado_correo },
      { name: 'fecha_ingreso', regex: REGEX.empleado_fecha },

      // Usuarios
      { name: 'nombre', regex: REGEX.usuario_nombre },
      { name: 'cedula_usuario', regex: REGEX.usuario_cedula },
      { name: 'pass_user', regex: REGEX.usuario_password },

      // Solicitudes
      { name: 'com_cedula', regex: REGEX.solicitud_cedula },
      { name: 'inst_director_cedula', regex: REGEX.solicitud_cedula },
      { name: 'part_cedula', regex: REGEX.solicitud_cedula },
      { name: 'com_telefono', regex: REGEX.solicitud_telefono },
      { name: 'inst_telefono', regex: REGEX.solicitud_telefono },
      { name: 'part_telefono', regex: REGEX.solicitud_telefono },
      { name: 'com_correo', regex: REGEX.solicitud_correo },
      { name: 'inst_correo', regex: REGEX.solicitud_correo },
      { name: 'part_correo', regex: REGEX.solicitud_correo },
      { name: 'com_nombre', regex: REGEX.solicitud_texto },
      { name: 'inst_nombre', regex: REGEX.solicitud_texto },
      { name: 'inst_direccion', regex: REGEX.solicitud_texto },
      { name: 'inst_director_nombre', regex: REGEX.solicitud_texto },
      { name: 'part_nombre', regex: REGEX.solicitud_texto },
      { name: 'part_apellido', regex: REGEX.solicitud_texto },
      { name: 'com_ambito', regex: REGEX.solicitud_texto },
      { name: 'com_sector', regex: REGEX.solicitud_texto },
      { name: 'problematica', regex: REGEX.solicitud_problematica },

      // Empresas
      { id: 'numero_rif', regex: /^\d{9}$/ },
      { id: 'numero_telefono', regex: /^\d{7}$/ },
      { name: 'rif', regex: REGEX.empresa_rif },
      { name: 'nombre_empresa', regex: REGEX.empresa_nombre },
      { name: 'telefono', regex: REGEX.empresa_telefono, maxlength: 20 },
      { name: 'domicilio_fiscal', regex: REGEX.empresa_direccion },

      // Proyectos
      { name: 'Codigo_p', regex: REGEX.proyecto_codigo },
      { name: 'observaciones', regex: REGEX.proyecto_texto, maxlength: 2500 },
      { name: 'estimacion_p', regex: REGEX.proyecto_estimacion },

      // Obras
      { name: 'titulo_obra', regex: REGEX.obra_titulo },
      { name: 'ubicacion_obra', regex: REGEX.obra_ubicacion },
      { name: 'periodo_ejecucion', regex: REGEX.obra_periodo },
      { name: 'numero_contrato', regex: REGEX.obra_numero_contrato },
      { name: 'mediciones_obra', regex: REGEX.obra_mediciones },
      { name: 'valuaciones', regex: REGEX.obra_valuaciones },
      { name: 'modificaciones_contrato', regex: REGEX.obra_modificaciones },
      { name: 'fecha_inicio', regex: REGEX.obra_fecha },
      { name: 'fecha_fin', regex: REGEX.obra_fecha },

      // Maquinaria
      { name: 'nombre_maquinaria', regex: REGEX.maquinaria_nombre },

      // Inspecciones
      { name: 'fecha_inspeccion', regex: REGEX.inspeccion_fecha },
      { name: 'observaciones', regex: REGEX.inspeccion_observaciones, maxlength: 255 },

      // Informe de Avance
      { name: 'observaciones', regex: REGEX.informe_observaciones, maxlength: 2000 },

      // Contrataciones
      { name: 'numero_contrato', regex: REGEX.contratacion_numero },
      { name: 'empresa_rif', regex: REGEX.contratacion_rif },
      { name: 'monto', regex: REGEX.contratacion_monto },
      { name: 'fecha_inicio_procedimiento', regex: REGEX.contratacion_fecha },
      { name: 'fecha_adjudicacion', regex: REGEX.contratacion_fecha },
      { name: 'fecha_registro', regex: REGEX.contratacion_fecha },
      { name: 'descripcion', regex: REGEX.contratacion_texto },
      { name: 'observacion', regex: REGEX.contratacion_texto }
    ];

    // Selecciona la regla más adecuada cuando un mismo name tiene varias.
    function seleccionarRegla(reglas, input) {
      if (reglas.length === 1) return reglas[0];
      const maxAttr = parseInt(input.getAttribute('maxlength'), 10);
      if (!isNaN(maxAttr)) {
        const exacta = reglas.find(function (r) { return r.maxlength === maxAttr; });
        if (exacta) return exacta;
        const candidatas = reglas.filter(function (r) {
          return !isNaN(r.maxlength) && r.maxlength >= maxAttr;
        });
        if (candidatas.length) {
          return candidatas.reduce(function (a, b) {
            return a.maxlength <= b.maxlength ? a : b;
          });
        }
      }
      // Sin maxlength o sin coincidencia: usar la regla más permisiva.
      return reglas.reduce(function (a, b) {
        return (b.maxlength || 0) >= (a.maxlength || 0) ? b : a;
      });
    }

    // Aplicar validación en tiempo real a inputs mapeados
    obtenerControlesValidables().forEach(function (input) {
      if (input.type === 'hidden') return;

      const reglas = REGLAS.filter(function (regla) {
        return (regla.name && input.name === regla.name) || (regla.id && input.id === regla.id);
      });
      if (!reglas.length) return;

      const regla = seleccionarRegla(reglas, input);
      const clave = input.name || input.id;
      const msg = MENSAJES[clave] || regla.mensaje || 'Formato inválido.';
      const hint = getOrCreateHint(input);
      hint.textContent = input.placeholder
        ? 'Ej. ' + input.placeholder.replace(/^Ej\.\s*/i, '')
        : msg;

      input._validarCampo = function () {
        return Validadores.validarTexto(input, regla.regex, msg);
      };
      input.addEventListener('input', input._validarCampo);
      input.addEventListener('blur', input._validarCampo);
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

    form.querySelectorAll('select').forEach(select => {
      const catalogo = MAPA_CATALOGOS[select.name];
      if (!catalogo) return;

      const hint = getOrCreateHint(select);
      hint.textContent = 'Seleccione una opción válida del catálogo.';
      select._validarCampo = () => Validadores.validarSelectCatalogo(select, catalogo);
      select.addEventListener('change', select._validarCampo);
      if (!select.disabled && (select.value || select.required)) select._validarCampo();
    });

    // 4. Selects genéricos requeridos
    form.querySelectorAll('select[required]:not([name="cargo"]):not([name="rol"]):not([name="tipo_solicitud"]):not([name="estatus"]):not([name="com_municipio"]):not([name="inst_municipio"]):not([name="part_municipio"]):not([name="tipo_problematica"]):not([name="tipo_maquinaria"]):not([name="tipo_inspeccion"]):not([name="tipo_contrato"]):not([name="modalidad"]):not([name="objeto"]):not([name="moneda_p"]):not([name="moneda_select"])').forEach(select => {
      const hint = getOrCreateHint(select);
      hint.textContent = 'Seleccione una opción.';
      select._validarCampo = () => Validadores.validarSelectRequerido(select);
      select.addEventListener('change', select._validarCampo);
    });

    // 5. Validación de fechas con comparación
    const fechaInicio = form.querySelector('[name="fecha_inicio"], [name="fecha_inicio_procedimiento"], [name="fecha_ingreso"]');
    const fechaFin = form.querySelector('[name="fecha_fin"], [name="fecha_adjudicacion"]');
    if (fechaInicio && fechaFin) {
      fechaInicio._validarCampo = () => Validadores.validarFecha(fechaInicio, null, fechaFin.value || null);
      fechaFin._validarCampo = () => Validadores.validarFecha(fechaFin, fechaInicio.value || null);
      fechaInicio.addEventListener('change', () => {
        fechaInicio._validarCampo();
        fechaFin._validarCampo();
      });
      fechaFin.addEventListener('change', () => {
        fechaFin._validarCampo();
        fechaInicio._validarCampo();
      });
    } else if (fechaInicio) {
      fechaInicio._validarCampo = () => Validadores.validarFecha(fechaInicio);
      fechaInicio.addEventListener('change', fechaInicio._validarCampo);
    } else if (fechaFin) {
      fechaFin._validarCampo = () => Validadores.validarFecha(fechaFin);
      fechaFin.addEventListener('change', fechaFin._validarCampo);
    }

    // 6. Números enteros (porcentaje, certificaciones, etc.)
    form.querySelectorAll('input[type="number"][min][max]').forEach(input => {
      const min = parseInt(input.getAttribute('min')) || 0;
      const max = parseInt(input.getAttribute('max')) || 100;
      const hint = getOrCreateHint(input);
      hint.textContent = `Número entero entre ${min} y ${max}.`;
      input._validarCampo = () => Validadores.validarEntero(input, min, max);
      input.addEventListener('input', input._validarCampo);
      input.addEventListener('blur', input._validarCampo);
    });

    // 6.b Selects con validación asíncrona de existencia (data-validar-endpoint)
    Validadores.initSelectAsync(form);

    obtenerControlesValidables().forEach(function (control) {
      if (control.value) validarControl(control, true);
    });

    form.addEventListener('invalid', function (event) {
      const control = event.target;
      if (control && control.validity && !control.validity.valid) {
        setInputState(control, false, obtenerMensajeNativo(control));
      }
    }, true);

    form.addEventListener('submit', function (event) {
      let primerInvalido = null;
      obtenerControlesValidables().forEach(function (control) {
        if (!validarControl(control, true) && !primerInvalido) {
          primerInvalido = control;
        }
      });

      if (primerInvalido) {
        event.preventDefault();
        event.stopPropagation();
        event.stopImmediatePropagation();
        form.classList.add('was-validated');
        primerInvalido.focus();
      }
    }, true);

    // 7. Prevenir envío si hay errores
    form.addEventListener('submit', function (e) {
      const invalidos = form.querySelectorAll('.is-invalid');
      const primerInvalido = Array.from(invalidos).find(function (control) {
        return !control.disabled && (control.type === 'hidden' || controlEstaVisible(control));
      });
      if (primerInvalido) {
        e.preventDefault();
        e.stopPropagation();
        form.classList.add('was-validated');
        primerInvalido.focus();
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
    document.querySelectorAll('form').forEach(function (form) {
      if (!form.dataset.validacionesRegexInited) {
        form.dataset.validacionesRegexInited = 'true';
        initFormulario(form);
      }
    });
  });

})();