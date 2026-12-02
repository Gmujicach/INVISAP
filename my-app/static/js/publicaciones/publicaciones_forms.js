/**
 * publicaciones_forms.js - Manejo de envío asíncrono (Fetch/AJAX) para formularios de Publicaciones
 * Formularios: Registrar Publicación (formRegistrarPublicacion) y Editar Publicación (formEditarPublicacion)
 * Compatible con la estrategia de respuesta dual del controlador (JSON para async, redirect/flash para tradicional)
 */

document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // FORMULARIO: Registrar Publicación
    // ==========================================
    const formRegister = document.getElementById('formRegistrarPublicacion');
    if (formRegister) {
        initFormAsyncSubmit(formRegister, {
            onSuccess: function (data) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                }
            }
        });
    }

    // ==========================================
    // FORMULARIO: Editar Publicación
    // ==========================================
    const formEdit = document.getElementById('formEditarPublicacion');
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
                    confirmButtonColor: '#08b324'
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
                    confirmButtonColor: '#08b324'
                });
                if (callbacks && typeof callbacks.onError === 'function') {
                    callbacks.onError(data);
                }
            }
        } catch (error) {
            // Error de red/servidor
            console.error('[Publicaciones] Error en fetch:', error);
            await Swal.fire({
                icon: 'error',
                title: 'Error de Conexión',
                text: 'No se pudo comunicar con el servidor. Intente nuevamente.',
                confirmButtonColor: '#08b324'
            });
        } finally {
            // Restaurar botón
            btnSubmit.disabled = false;
            btnSubmit.innerHTML = textoOriginal;
        }
    });
}

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.PublicacionForms = {
        initFormAsyncSubmit
    };
}