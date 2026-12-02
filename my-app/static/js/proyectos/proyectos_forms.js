/**
 * proyectos_forms.js - Manejo de envío asíncrono (Fetch/AJAX) para formularios de Proyectos
 * Formularios: Registrar Proyecto (formRegistrarProyecto) y Editar Proyecto (formEditarProyecto)
 * Compatible con la estrategia de respuesta dual del controlador (JSON para async, redirect/flash para tradicional)
 */

document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // FORMULARIO: Registrar Proyecto (modal)
    // ==========================================
    const formRegister = document.getElementById('formRegistrarProyecto');
    if (formRegister) {
        initFormAsyncSubmit(formRegister, {
            onSuccess: function (data) {
                // Cerrar modal y refrescar listado
                const modalEl = document.getElementById('modalRegistrarProyecto');
                if (modalEl && window.bootstrap) {
                    const modal = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
                    modal.hide();
                }
                if (data.redirect) {
                    window.location.href = data.redirect;
                } else {
                    window.location.href = "{{ url_for('home_bp.viewFormProyectos') }}";
                }
            }
        });
    }

    // ==========================================
    // FORMULARIO: Editar Proyecto
    // ==========================================
    const formEdit = document.getElementById('formEditarProyecto');
    if (formEdit) {
        initFormAsyncSubmit(formEdit, {
            onSuccess: function (data) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                } else {
                    window.location.href = "{{ url_for('home_bp.viewFormProyectos') }}";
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
                    confirmButtonColor: '#00b33c'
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
                    confirmButtonColor: '#00b33c'
                });
                if (callbacks && typeof callbacks.onError === 'function') {
                    callbacks.onError(data);
                }
            }
        } catch (error) {
            // Error de red/servidor
            console.error('[Proyectos] Error en fetch:', error);
            await Swal.fire({
                icon: 'error',
                title: 'Error de Conexión',
                text: 'No se pudo comunicar con el servidor. Intente nuevamente.',
                confirmButtonColor: '#00b33c'
            });
        } finally {
            // Restaurar botón
            btnSubmit.disabled = false;
            btnSubmit.innerHTML = textoOriginal;
        }
    });
}

/**
 * Eliminar proyecto con confirmación SweetAlert2 (Fetch/AJAX)
 * @param {string} codigo - Código del proyecto a eliminar
 * @param {HTMLElement} boton - Botón que disparó la acción (para obtener URL y estado visual)
 */
async function eliminarProyectoFetch(codigo, boton) {
    const confirmResult = await Swal.fire({
        title: '¿Estás seguro?',
        text: "Esta acción no se puede deshacer. El proyecto será eliminado permanentemente.",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#dc3545',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Sí, eliminar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
    });

    if (!confirmResult.isConfirmed) return;

    // Deshabilitar botón y mostrar spinner
    if (boton) {
        boton.disabled = true;
        boton.innerHTML = '<i class="bi bi-arrow-repeat"></i>';
    }

    try {
        const url = boton ? boton.getAttribute('data-delete-url') : `/eliminar-proyecto/${codigo}`;
        const response = await fetch(url, {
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
                text: data.message || 'Proyecto eliminado correctamente.',
                timer: 2000,
                showConfirmButton: false
            });
            if (data.redirect) {
                window.location.href = data.redirect;
            } else {
                window.location.href = "{{ url_for('home_bp.viewFormProyectos') }}";
            }
        } else {
            await Swal.fire({
                icon: 'error',
                title: 'Error',
                text: (data && data.message) || 'No se pudo eliminar el proyecto.'
            });
        }
    } catch (error) {
        console.error('[Proyectos] Error al eliminar:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'Error de conexión con el servidor.'
        });
    } finally {
        if (boton) {
            boton.disabled = false;
            boton.innerHTML = '<i class="bi bi-trash"></i>';
        }
    }
}

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.ProyectoForms = {
        initFormAsyncSubmit,
        eliminarProyectoFetch
    };
}