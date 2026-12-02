(function () {
  'use strict';

  const botonesOriginales = new WeakMap();
  const formulariosEnviando = new WeakSet();

  function guardarEstadoInicial(formulario) {
    if (botonesOriginales.has(formulario)) return;

    botonesOriginales.set(
      formulario,
      Array.from(formulario.querySelectorAll('button[type="submit"], input[type="submit"]')).map(function (boton) {
        return {
          boton: boton,
          contenido: boton.tagName === 'BUTTON' ? boton.innerHTML : boton.value,
          deshabilitado: boton.disabled
        };
      })
    );
  }

  function mostrarRespuesta(formulario, mensaje, exito, urlContinuar, categoria) {
    let aviso = formulario.querySelector(':scope > .ajax-form-feedback');
    if (!aviso) {
      aviso = document.createElement('div');
      aviso.className = 'ajax-form-feedback alert mt-3';
      formulario.appendChild(aviso);
    }

    const tipoAviso = exito ? 'success' : (
      categoria === 'info' ? 'info' : categoria === 'warning' ? 'warning' : 'danger'
    );
    aviso.className = 'ajax-form-feedback alert mt-3 alert-' + tipoAviso;
    aviso.setAttribute('role', tipoAviso === 'danger' || tipoAviso === 'warning' ? 'alert' : 'status');
    aviso.setAttribute('aria-live', tipoAviso === 'danger' || tipoAviso === 'warning' ? 'assertive' : 'polite');
    aviso.textContent = mensaje;

    if (exito && urlContinuar) {
      const enlace = document.createElement('a');
      enlace.href = urlContinuar;
      enlace.className = 'alert-link ms-2';
      enlace.textContent = 'Continuar';
      aviso.appendChild(enlace);
    }

    aviso.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function esRespuestaExitosa(datos, respuesta) {
    if (datos && typeof datos.success === 'boolean') return datos.success;
    if (datos && typeof datos.exito === 'boolean') return datos.exito;
    if (datos && datos.status) return datos.status === 'success';
    return respuesta.ok;
  }

  function obtenerMensaje(datos) {
    if (!datos) return '';
    return datos.message || datos.mensaje || datos.error || '';
  }

  async function enviarFormulario(formulario, submitter) {
    if (formulariosEnviando.has(formulario)) return;
    formulariosEnviando.add(formulario);
    guardarEstadoInicial(formulario);

    const estadosBotones = botonesOriginales.get(formulario);
    const boton = submitter && submitter.form === formulario
      ? submitter
      : formulario.querySelector('button[type="submit"], input[type="submit"]');

    if (boton) {
      boton.disabled = true;
      if (boton.tagName === 'BUTTON') {
        boton.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Enviando...';
      } else {
        boton.value = 'Enviando...';
      }
    }
    formulario.setAttribute('aria-busy', 'true');

    try {
      const datosFormulario = new FormData(formulario);
      if (submitter && submitter.name && !datosFormulario.has(submitter.name)) {
        datosFormulario.append(submitter.name, submitter.value);
      }

      const respuesta = await fetch(formulario.action || window.location.href, {
        method: 'POST',
        body: datosFormulario,
        credentials: 'same-origin',
        headers: {
          'Accept': 'application/json',
          'X-Requested-With': 'XMLHttpRequest'
        }
      });

      const contentType = respuesta.headers.get('Content-Type') || '';
      const disposition = respuesta.headers.get('Content-Disposition') || '';
      if (respuesta.ok && disposition.toLowerCase().indexOf('attachment') !== -1) {
        const archivo = await respuesta.blob();
        const nombre = (disposition.match(/filename\*?=(?:UTF-8''|")?([^";]+)/i) || [])[1];
        const enlace = document.createElement('a');
        const urlArchivo = URL.createObjectURL(archivo);
        enlace.href = urlArchivo;
        try {
          enlace.download = nombre ? decodeURIComponent(nombre.replace(/"/g, '')) : 'descarga';
        } catch (_error) {
          enlace.download = nombre ? nombre.replace(/"/g, '') : 'descarga';
        }
        document.body.appendChild(enlace);
        enlace.click();
        enlace.remove();
        window.setTimeout(function () { URL.revokeObjectURL(urlArchivo); }, 1000);
        return;
      }

      if (!contentType.toLowerCase().includes('application/json')) {
        const contenido = await respuesta.text();
        const texto = contentType.toLowerCase().includes('text/plain')
          ? contenido.trim()
          : '';
        throw new Error(texto || 'El servidor devolvió una respuesta inesperada. Inténtalo nuevamente.');
      }

      const datos = await respuesta.json();
      const exito = esRespuestaExitosa(datos, respuesta);
      const mensaje = obtenerMensaje(datos) || (
        exito ? 'La operación se completó correctamente.' : 'No se pudo procesar el formulario.'
      );
      const categoria = datos.category || (exito ? 'success' : 'error');
      const redireccion = datos.redirect_url || datos.redirect || null;

      if (
        !exito &&
        formulario.querySelector('.g-recaptcha') &&
        window.grecaptcha &&
        typeof window.grecaptcha.reset === 'function'
      ) {
        window.grecaptcha.reset();
      }

      if (exito && redireccion && formulario.hasAttribute('data-ajax-follow-redirect')) {
        window.location.assign(redireccion);
        return;
      }

      if (exito) {
        formulario.querySelectorAll('input[type="password"], input[name="password_actual"]').forEach(function (campo) {
          campo.value = '';
        });
      }

      mostrarRespuesta(formulario, mensaje, exito, exito ? redireccion : null, categoria);
      if (exito && formulario.hasAttribute('data-ajax-reset')) formulario.reset();
    } catch (error) {
      mostrarRespuesta(
        formulario,
        error instanceof Error ? error.message : 'Error de conexión al enviar el formulario.',
        false,
        null,
        'error'
      );
    } finally {
      formulariosEnviando.delete(formulario);
      formulario.removeAttribute('aria-busy');
      estadosBotones.forEach(function (estado) {
        estado.boton.disabled = estado.deshabilitado;
        if (estado.boton.tagName === 'BUTTON') estado.boton.innerHTML = estado.contenido;
        else estado.boton.value = estado.contenido;
      });
    }
  }

  document.querySelectorAll('form').forEach(guardarEstadoInicial);

  document.addEventListener('submit', function (evento) {
    const formulario = evento.target;
    if (!(formulario instanceof HTMLFormElement) || evento.defaultPrevented) return;
    if ((formulario.method || 'get').toUpperCase() !== 'POST') return;
    if (formulario.hasAttribute('data-native-submit')) return;

    evento.preventDefault();
    enviarFormulario(formulario, evento.submitter || null);
  });
})();
