// Script para validaciones Regex Frontend y peticiones AJAX (SPA)
let todasLasSolicitudes = [];
let paginaActual = 1;
let registrosPorPagina = 5;
let busquedaActual = '';
let lastActionTime = 0;
const MIN_ACTION_INTERVAL = 1000; // 1 segundo entre acciones

function mostrarErrorBoton(btn, mensaje) {
    if (!btn) return;
    const originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `<i class="bi bi-exclamation-triangle me-1"></i> ${mensaje}`;
    btn.classList.add('btn-danger');
    btn.classList.remove('btn-info', 'btn-warning', 'btn-danger', 'btn-outline-info', 'btn-outline-warning', 'btn-outline-danger');
    btn.classList.add('btn-accion-eliminar');
    setTimeout(() => {
        btn.disabled = false;
        btn.innerHTML = originalHtml;
        btn.classList.remove('btn-danger', 'btn-accion-eliminar');
    }, 3000);
}

function validarAccion(btn, accionNombre) {
    const accionPermiso = accionNombre === 'ver detalles' ? 'ver' : accionNombre;
    const permisos = window.INVISAP_RBAC && window.INVISAP_RBAC.permissions
        ? window.INVISAP_RBAC.permissions.solicitudes
        : null;
    if (!permisos || permisos[accionPermiso] !== true) {
        if (btn) btn.disabled = true;
        if (typeof Swal !== 'undefined') {
            Swal.fire({
                icon: 'warning',
                title: 'Permiso denegado',
                text: `No tienes permiso para ${accionPermiso} solicitudes.`
            });
        }
        return false;
    }

    // Rate limiting
    const ahora = Date.now();
    if (ahora - lastActionTime < MIN_ACTION_INTERVAL) {
        mostrarErrorBoton(btn, 'Espere un momento...');
        return false;
    }
    lastActionTime = ahora;
    
    // Prevenir doble click
    if (btn.disabled) {
        return false;
    }
    
    return true;
}

function renderizarSolicitudes(solicitudes) {
    const tbody = document.querySelector('#tbody_solicitudes');
    tbody.innerHTML = '';
    const permisos = window.INVISAP_RBAC && window.INVISAP_RBAC.permissions
        ? window.INVISAP_RBAC.permissions.solicitudes || {}
        : {};
    const puedeEditar = permisos.editar === true;
    const puedeEliminar = permisos.eliminar === true;

    if (solicitudes.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">No hay solicitudes registradas.</td></tr>';
        document.getElementById('widget-pendientes').innerText = 0;
        document.getElementById('widget-en-proceso').innerText = 0;
        document.getElementById('widget-completadas').innerText = 0;
        document.getElementById('widget-total').innerText = 0;
        document.getElementById('pagination_container').style.display = 'none';
        return;
    }

    const inicio = (paginaActual - 1) * registrosPorPagina;
    const fin = Math.min(inicio + registrosPorPagina, solicitudes.length);
    const paginaSolicitudes = solicitudes.slice(inicio, fin);

    let html = '';
    paginaSolicitudes.forEach(s => {
        const cedulaFormateada = window.INVISAPCedula
            ? window.INVISAPCedula.format(s.cedula_persona)
            : (s.cedula_persona || '—');
        let badgeEstatus = '';
        if (s.estatus_solicitud === 'Pendiente') {
            badgeEstatus = '<span class="badge rounded-pill bg-warning text-dark"><i class="bi bi-clock-history me-1"></i>Pendiente</span>';
        } else if (s.estatus_solicitud === 'En Proceso') {
            badgeEstatus = '<span class="badge rounded-pill bg-primary"><i class="bi bi-arrow-repeat me-1"></i>En Proceso</span>';
        } else if (s.estatus_solicitud === 'Completada' || s.estatus_solicitud === 'Procesada') {
            badgeEstatus = '<span class="badge rounded-pill bg-success"><i class="bi bi-check-circle me-1"></i>Completada</span>';
        } else {
            badgeEstatus = `<span class="badge rounded-pill bg-secondary">${s.estatus_solicitud}</span>`;
        }

        html += `<tr id="solicitud_${s.id_solicitud}">
            <td class="text-muted fw-semibold">#${s.id_solicitud}</td>
            <td>
              <div class="d-flex flex-column">
                <span class="fw-bold">${s.nombre_solicitante || '—'}</span>
                <small class="text-muted">C.I: ${cedulaFormateada || '—'}</small>
              </div>
            </td>
            <td>
              <span class="badge bg-light text-dark border"><i class="bi bi-tag me-1"></i>${s.tipo_solicitud}</span>
            </td>
            <td>
              ${badgeEstatus}
            </td>
            <td style="max-width:200px;">
              <span class="problematica-truncate" title="${(s.problematica || '').replace(/"/g, '"')}">${s.problematica || ''}</span>
            </td>
            <td>${s.fecha_formateada || s.fecha}</td>
            <td class="acciones">
              <div class="btn-acciones">
                <a href="javascript:void(0);" class="btn btn-sm btn-accion btn-accion-ver" title="Ver detalles" aria-label="Ver detalles de la solicitud" onclick="verDetallesSolicitud(${s.id_solicitud}, this);">
                  <i class="bi bi-eye"></i>
                </a>
                <button type="button" class="btn btn-sm btn-accion btn-accion-editar" title="${puedeEditar ? 'Editar solicitud' : 'No tienes permiso para modificar solicitudes.'}" aria-label="Editar solicitud" data-rbac-module="solicitudes" data-rbac-action="editar" ${puedeEditar ? '' : 'disabled'} onclick="abrirModalEditar(${s.id_solicitud}, this);">
                  <i class="bi bi-pencil-square"></i>
                </button>
                <button type="button" class="btn btn-sm btn-accion btn-accion-eliminar" title="${puedeEliminar ? 'Eliminar solicitud' : 'No tienes permiso para eliminar solicitudes.'}" aria-label="Eliminar solicitud" data-rbac-module="solicitudes" data-rbac-action="eliminar" ${puedeEliminar ? '' : 'disabled'} onclick="eliminarSolicitudAjax(${s.id_solicitud}, this);">
                  <i class="bi bi-trash"></i>
                </button>
              </div>
            </td>
          </tr>`;
    });

    tbody.innerHTML = html;

    const totalPaginas = Math.ceil(solicitudes.length / registrosPorPagina);
    document.getElementById('info_registros').textContent = `Mostrando ${inicio + 1} a ${fin} de ${solicitudes.length} registros`;
    renderizarControlesPaginacion(totalPaginas);
    document.getElementById('pagination_container').style.display = 'flex';
}

function renderizarControlesPaginacion(totalPaginas) {
    const controls = document.getElementById('pagination_controls');
    controls.innerHTML = '';

    const botonAnterior = document.createElement('li');
    botonAnterior.className = `page-item ${paginaActual === 1 ? 'disabled' : ''}`;
    botonAnterior.innerHTML = `<button class="page-link" onclick="cambiarPagina(${paginaActual - 1})">Anterior</button>`;
    controls.appendChild(botonAnterior);

    for (let i = 1; i <= totalPaginas; i++) {
        const li = document.createElement('li');
        li.className = `page-item ${i === paginaActual ? 'active' : ''}`;
        li.innerHTML = `<button class="page-link" onclick="cambiarPagina(${i})">${i}</button>`;
        controls.appendChild(li);
    }

    const botonSiguiente = document.createElement('li');
    botonSiguiente.className = `page-item ${paginaActual === totalPaginas ? 'disabled' : ''}`;
    botonSiguiente.innerHTML = `<button class="page-link" onclick="cambiarPagina(${paginaActual + 1})">Siguiente</button>`;
    controls.appendChild(botonSiguiente);
}

window.cambiarPagina = function(nuevaPagina) {
    const totalPaginas = Math.ceil(todasLasSolicitudes.length / registrosPorPagina);
    if (nuevaPagina < 1 || nuevaPagina > totalPaginas) return;
    paginaActual = nuevaPagina;
    aplicarBusquedaYRenderizar();
    document.getElementById('registros_por_pagina').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
};

window.buscarSolicitudes = function(termino) {
    busquedaActual = termino;
    paginaActual = 1;
    aplicarBusquedaYRenderizar();
};

function aplicarBusquedaYRenderizar() {
    let solicitudesFiltradas = todasLasSolicitudes;
    if (busquedaActual.trim()) {
        const term = busquedaActual.toLowerCase();
        const cedulaTerm = window.INVISAPCedula
            ? window.INVISAPCedula.normalize(term)
            : term.replace(/\./g, '');
        solicitudesFiltradas = solicitudesFiltradas.filter(s =>
            (s.nombre_solicitante && s.nombre_solicitante.toLowerCase().includes(term)) ||
            (s.cedula_persona && String(s.cedula_persona).includes(cedulaTerm)) ||
            (s.tipo_solicitud && s.tipo_solicitud.toLowerCase().includes(term)) ||
            (s.problematica && s.problematica.toLowerCase().includes(term)) ||
            (`#${s.id_solicitud}`.includes(term))
        );
    }
    renderizarSolicitudes(solicitudesFiltradas);
}

function cargarSolicitudes() {
    fetch('/api/obtener-solicitudes-json')
        .then(res => {
            if (res.status === 401) {
                if (typeof Swal !== 'undefined') {
                    Swal.fire('Sesión expirada', 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 'warning')
                        .then(() => window.location.href = '/login');
                } else {
                    alert('Su sesión ha expirado. Por favor, inicie sesión nuevamente.');
                    window.location.href = '/login';
                }
                throw new Error('Sesión expirada');
            }
            return res.json();
        })
        .then(data => {
            todasLasSolicitudes = Array.isArray(data) ? data : [];
            paginaActual = 1;
            busquedaActual = '';
            const searchInput = document.getElementById('search');
            if (searchInput) searchInput.value = '';
            actualizarEstadisticas(todasLasSolicitudes);
            renderizarSolicitudes(todasLasSolicitudes);
        })
        .catch(err => {
            if (err.message !== 'Sesión expirada') {
                console.error('Error recargando tabla:', err);
                if (!todasLasSolicitudes.length && window.__SOLICITUDES_INICIALES__) {
                    todasLasSolicitudes = window.__SOLICITUDES_INICIALES__;
                    actualizarEstadisticas(todasLasSolicitudes);
                    renderizarSolicitudes(todasLasSolicitudes);
                }
            }
        });
}

function actualizarEstadisticas(solicitudes) {
    let contPendiente = 0;
    let contProceso = 0;
    let contCompletada = 0;
    solicitudes.forEach(s => {
        if (s.estatus_solicitud === 'Pendiente') contPendiente++;
        else if (s.estatus_solicitud === 'En Proceso') contProceso++;
        else if (s.estatus_solicitud === 'Completada' || s.estatus_solicitud === 'Procesada') contCompletada++;
    });
    document.getElementById('widget-pendientes').innerText = contPendiente;
    document.getElementById('widget-en-proceso').innerText = contProceso;
    document.getElementById('widget-completadas').innerText = contCompletada;
    document.getElementById('widget-total').innerText = solicitudes.length;
}

document.addEventListener("DOMContentLoaded", function() {
    const formCrearSolicitud = document.getElementById('formCrearSolicitud');
    if (formCrearSolicitud) {
        formCrearSolicitud.addEventListener("submit", async function(e) {
            e.preventDefault();
            await procesarFormulario(formCrearSolicitud, '/api/solicitudes/crear', 'POST', 'modalCrearSolicitud');
        });
    }

    const formEditarSolicitud = document.getElementById('formEditarSolicitud');
    if (formEditarSolicitud) {
        formEditarSolicitud.addEventListener("submit", async function(e) {
            e.preventDefault();
            await procesarFormulario(formEditarSolicitud, '/api/solicitudes/actualizar', 'PUT', 'modalEditarSolicitud');
        });
    }

    const selectRegistros = document.getElementById('registros_por_pagina');
    if (selectRegistros) {
        selectRegistros.value = registrosPorPagina;
        selectRegistros.addEventListener('change', function() {
            registrosPorPagina = parseInt(this.value);
            paginaActual = 1;
            aplicarBusquedaYRenderizar();
        });
    }

    cargarSolicitudes();
});

async function procesarFormulario(form, url, method, modalId) {
    const cedulaInputs = form.querySelectorAll('input[name$="_cedula"]');
    const telefonoInputs = form.querySelectorAll('input[name$="_telefono"]');
    const problematicaInput = form.querySelector('textarea[name="problematica"]');
    
    let cedulaValida = true;
    cedulaInputs.forEach(input => {
        if (!input.disabled && input.value) {
            if (!/^(?:\d{7,8}|\d{1,2}\.\d{3}\.\d{3})$/.test(input.value)) {
                if (typeof Swal !== 'undefined') {
                    Swal.fire('Atención', 'Cédula inválida. Debe tener 7 u 8 dígitos.', 'warning');
                } else {
                    alert("Cédula inválida. Debe tener 7 u 8 dígitos.");
                }
                input.focus();
                cedulaValida = false;
            }
        }
    });
    if (!cedulaValida) return;

    let telValido = true;
    telefonoInputs.forEach(input => {
        if (!input.disabled && input.value) {
                    if (!/^(0414|0424|0412|0416|0426|0251|0212)-?\d{7}$/.test(input.value)) {
                        if (typeof Swal !== 'undefined') {
                            Swal.fire('Teléfono Inválido', 'Formato inválido. Use 0424-1234567 o 04241234567.', 'warning');
                        } else {
                            alert("Teléfono inválido. Use Ej.: 0424-1234567 o 04241234567");
                        }
                input.focus();
                telValido = false;
            }
        }
    });
    if (!telValido) return;

    if (problematicaInput && problematicaInput.value.trim().length < 15) {
        if (typeof Swal !== 'undefined') {
            Swal.fire('Atención', 'La problemática debe tener al menos 15 caracteres para ser descriptiva.', 'warning');
        } else {
            alert("La problemática debe tener al menos 15 caracteres.");
        }
        problematicaInput.focus();
        return;
    }

    const formData = new FormData(form);
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    try {
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Procesando...';
        submitBtn.disabled = true;

        const response = await fetch(url, {
            method: method,
            body: formData
        });
        
        // Manejar sesión expirada (401)
        if (response.status === 401) {
            if (typeof Swal !== 'undefined') {
                await Swal.fire('Sesión expirada', 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 'warning');
            } else {
                alert('Su sesión ha expirado. Por favor, inicie sesión nuevamente.');
            }
            window.location.href = '/login';
            return;
        }
        
        const result = await response.json();
        
        if (response.ok && result.status === 'success') {
            var myModalEl = document.getElementById(modalId);
            var modal = bootstrap.Modal.getInstance(myModalEl);
            if (modal) {
                modal.hide();
            }
            
            if(modalId === 'modalCrearSolicitud') form.reset();

            if (typeof Swal !== 'undefined') {
                Swal.fire({
                    icon: 'success',
                    title: '¡Éxito!',
                    text: result.message,
                    timer: 2000,
                    showConfirmButton: false
                });
            } else {
                alert("¡Éxito! " + result.message);
            }
            
            await cargarSolicitudes();
            
        } else {
            if (typeof Swal !== 'undefined') {
                Swal.fire('Error', result.message, 'error');
            } else {
                alert("Error: " + result.message);
            }
        }
    } catch (error) {
        console.error("Error en la petición:", error);
        alert("Ocurrió un error inesperado al enviar la solicitud.");
    } finally {
        if (submitBtn) {
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        }
    }
}

// 3. Función para eliminar vía AJAX
window.eliminarSolicitudAjax = async function(id_solicitud, btnElement = null) {
    const btn = btnElement || event?.target?.closest('button, a');
    if (!validarAccion(btn, 'eliminar')) return;
    
    if (typeof Swal !== 'undefined') {
        const result = await Swal.fire({
            title: '¿Estás seguro?',
            text: "Esta acción no se puede deshacer.",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: 'Sí, eliminar',
            cancelButtonText: 'Cancelar'
        });
        
        if (!result.isConfirmed) return;
    } else {
        if (!confirm('¿Estás seguro de que deseas eliminar esta solicitud? Esta acción no se puede deshacer.')) return;
    }

    const originalHtml = btn?.innerHTML;
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i> Eliminando...';
    }

    try {
        const response = await fetch(`/api/solicitudes/eliminar/${id_solicitud}`, {
            method: 'DELETE'
        });
        
        // Manejar sesión expirada (401)
        if (response.status === 401) {
            if (typeof Swal !== 'undefined') {
                await Swal.fire('Sesión expirada', 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 'warning');
            } else {
                alert('Su sesión ha expirado. Por favor, inicie sesión nuevamente.');
            }
            window.location.href = '/login';
            return;
        }
        
        const result = await response.json();
        
        if (response.ok && result.status === 'success') {
            if (typeof Swal !== 'undefined') {
                Swal.fire('Eliminada', result.message, 'success');
            } else {
                alert(result.message);
            }
            await cargarSolicitudes();
        } else {
            if (typeof Swal !== 'undefined') {
                Swal.fire('Error', result.message, 'error');
            } else {
                alert("Error: " + result.message);
            }
        }
    } catch (error) {
        console.error("Error al eliminar:", error);
        alert("Ocurrió un error inesperado al intentar eliminar la solicitud.");
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalHtml;
        }
    }
}

// 4. Función para cargar datos al Modal de Editar
window.abrirModalEditar = async function(id_solicitud, btnElement = null) {
    const btn = btnElement || event?.target?.closest('button');
    if (!validarAccion(btn, 'editar')) return;

    const originalHtml = btn?.innerHTML;
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i> Cargando...';
    }

    try {
        const response = await fetch(`/api/solicitudes/${id_solicitud}`);
        
        // Manejar sesión expirada (401)
        if (response.status === 401) {
            if (typeof Swal !== 'undefined') {
                await Swal.fire('Sesión expirada', 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 'warning');
            } else {
                alert('Su sesión ha expirado. Por favor, inicie sesión nuevamente.');
            }
            window.location.href = '/login';
            return;
        }
        
        const result = await response.json();
        
        if (response.ok && result.status === 'success') {
            const data = result.data;
            document.getElementById('edit_id_solicitud').value = data.id_solicitud;
            document.getElementById('edit_solicitud_id_title').innerText = `#${data.id_solicitud}`;
            document.getElementById('edit_estatus_solicitud').value = data.estatus_solicitud;
            document.getElementById('edit_problematica').value = data.problematica;
            
            var editModal = new bootstrap.Modal(document.getElementById('modalEditarSolicitud'));
            editModal.show();
        } else {
            if (typeof Swal !== 'undefined') {
                Swal.fire('Error', 'No se pudo cargar la información de la solicitud.', 'error');
            } else {
                alert("No se pudo cargar la información de la solicitud.");
            }
        }
    } catch(err) {
        console.error(err);
        if (typeof Swal !== 'undefined') {
            Swal.fire('Error', 'Error de conexión al cargar la solicitud.', 'error');
        } else {
            alert("Error de conexión.");
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalHtml;
        }
    }
}

// 5. Función para ver detalles
window.verDetallesSolicitud = async function(id_solicitud, btnElement = null) {
    const btn = btnElement || event?.target?.closest('a, button');
    if (!validarAccion(btn, 'ver detalles')) return;

    const originalHtml = btn?.innerHTML;
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i> Cargando...';
    }

    try {
        // Verificar que la solicitud existe antes de navegar
        const response = await fetch(`/api/solicitudes/${id_solicitud}`);
        
        // Manejar sesión expirada (401)
        if (response.status === 401) {
            if (typeof Swal !== 'undefined') {
                await Swal.fire('Sesión expirada', 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 'warning');
            } else {
                alert('Su sesión ha expirado. Por favor, inicie sesión nuevamente.');
            }
            window.location.href = '/login';
            return;
        }
        
        const result = await response.json();
        
        if (response.ok && result.status === 'success') {
            window.location.href = `/detalles-solicitud/${id_solicitud}`;
        } else {
            if (typeof Swal !== 'undefined') {
                Swal.fire('Error', 'La solicitud no existe o no se pudo cargar.', 'error');
            } else {
                alert("La solicitud no existe o no se pudo cargar.");
            }
            if (btn) {
                btn.disabled = false;
                btn.innerHTML = originalHtml;
            }
        }
    } catch(err) {
        console.error(err);
        if (typeof Swal !== 'undefined') {
            Swal.fire('Error', 'Error de conexión al verificar la solicitud.', 'error');
        } else {
            alert("Error de conexión.");
        }
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalHtml;
        }
    }
}
