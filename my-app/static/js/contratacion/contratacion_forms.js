/**
 * contratacion_forms.js - Manejo de envío asíncrono (Fetch/AJAX) para formularios de Contrataciones
 * Formularios: Registrar Contratación (formContratacion) y Editar Contratación (formContratacionM)
 * Compatible con la estrategia de respuesta dual del controlador (JSON para async, redirect/flash para tradicional)
 */

document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // FORMULARIO: Registrar Contratación (modal)
    // ==========================================
    const formRegister = document.getElementById('formContratacion');
    if (formRegister) {
        initFormAsyncSubmit(formRegister, {
            onSuccess: function (data) {
                // Cerrar modal y refrescar listado
                const modalEl = document.getElementById('modalContratacion');
                if (modalEl && window.bootstrap) {
                    const modal = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
                    modal.hide();
                }
                if (data.redirect) {
                    window.location.href = data.redirect;
                }
            }
        });
    }

    // ==========================================
    // FORMULARIO: Editar Contratación
    // ==========================================
    const formEdit = document.getElementById('formContratacionM');
    if (formEdit) {
        initFormAsyncSubmit(formEdit, {
            onSuccess: function (data) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                }
            }
        });
    }
});

/**
 * Inicializa el envío asíncrono para un formulario
 * @param {HTMLFormElement} form - Elemento formulario
 * @param {Object} callbacks - Callbacks opcionales onSuccess(data), onError(data)
 */
function initFormAsyncSubmit(form, callbacks) {
    const btnSubmit = form.querySelector('button[type="submit"]');
    if (!btnSubmit) return;

    const textoOriginal = btnSubmit.innerHTML;

    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        // Validación HTML5 nativa + ValidacionesRegex (marca campos .is-invalid)
        if (form.querySelector('.is-invalid') || !form.checkValidity()) {
            form.classList.add('was-validated');
            const primerInvalido = form.querySelector('.is-invalid, :invalid');
            if (primerInvalido) primerInvalido.focus();
            return;
        }

        // Bloqueo de seguridad: evitar doble clic
        btnSubmit.disabled = true;
        btnSubmit.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Procesando...';

        try {
            const formData = new FormData(form);

            const response = await fetch(form.action, {
                method: form.method || 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest' // Header crítico para detección dual en backend
                }
            });

            const data = await response.json();

            if (response.ok && data.success) {
                // Éxito: SweetAlert2 + callback opcional
                await Swal.fire({
                    icon: 'success',
                    title: '¡Operación Exitosa!',
                    text: data.message,
                    confirmButtonColor: '#2d6a4f'
                });
                if (callbacks && typeof callbacks.onSuccess === 'function') {
                    callbacks.onSuccess(data);
                }
            } else {
                // Error de validación/negocio: SweetAlert2 con mensaje del servidor
                await Swal.fire({
                    icon: 'error',
                    title: 'Error de Validación',
                    text: data.message || 'Verifique los datos ingresados.',
                    confirmButtonColor: '#2d6a4f'
                });
                if (callbacks && typeof callbacks.onError === 'function') {
                    callbacks.onError(data);
                }
            }
        } catch (error) {
            // Error de red/servidor
            console.error('[Contrataciones] Error en fetch:', error);
            await Swal.fire({
                icon: 'error',
                title: 'Error de Conexión',
                text: 'No se pudo comunicar con el servidor. Intente nuevamente.',
                confirmButtonColor: '#2d6a4f'
            });
        } finally {
            // Restaurar botón
            btnSubmit.disabled = false;
            btnSubmit.innerHTML = textoOriginal;
        }
    });
}

/**
 * Eliminar contratación con confirmación SweetAlert2 (Fetch/AJAX)
 * @param {number} id - ID de la contratación a eliminar
 */
async function eliminarContratacionFetch(id) {
    const confirmResult = await Swal.fire({
        title: '¿Estás seguro?',
        text: "Esta acción no se puede deshacer. La contratación será eliminada permanentemente.",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#dc3545',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Sí, eliminar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
    });

    if (!confirmResult.isConfirmed) return;

    try {
        const response = await fetch(`/contrataciones/eliminar-contratacion/${id}`, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        });

        const data = await response.json();

        if (response.ok && data.success) {
            await Swal.fire({
                icon: 'success',
                title: '¡Eliminado!',
                text: data.message || 'Contratación eliminada correctamente.',
                timer: 2000,
                showConfirmButton: false
            });
            if (data.redirect) {
                window.location.href = data.redirect;
            }
        } else {
            await Swal.fire({
                icon: 'error',
                title: 'Error',
                text: (data && data.message) || 'No se pudo eliminar la contratación.'
            });
        }
    } catch (error) {
        console.error('[Contrataciones] Error al eliminar:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'Error de conexión con el servidor.'
        });
    }
}

/**
 * Ver detalle de contratación (Fetch/AJAX) - usado por botón Ver en listado
 * @param {number} id - ID de la contratación
 */
async function verContratacionDetalleFetch(id) {
    // El detalle se maneja inline en el template form_contratacion.html
    // Esta función se mantiene para compatibilidad
    try {
        const response = await fetch(`/api/contrataciones/${id}`, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        const data = await response.json();
        
        if (response.ok && data.success) {
            // Mostrar en modal si existe
            if (typeof window.mostrarDetalleContratacion === 'function') {
                window.mostrarDetalleContratacion(data.contratacion);
            }
        } else {
            throw new Error(data.message || 'No se pudo obtener el detalle');
        }
    } catch (error) {
        console.error('[Contrataciones] Error al ver detalle:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'No se pudo obtener el detalle de la contratación.'
        });
    }
}

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.ContratacionForms = {
        initFormAsyncSubmit,
        eliminarContratacionFetch,
        verContratacionDetalleFetch
    };
}