/**
 * empresas_forms.js - Manejo de envío asíncrono (Fetch/AJAX) para formularios de Empresas
 * Formularios: Registrar Empresa (formRegistroEmpresa) y Editar Empresa (formEditarEmpresa)
 * Compatible con la estrategia de respuesta dual del controlador (JSON para async, redirect/flash para tradicional)
 */

document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // FORMULARIO: Registrar Empresa
    // ==========================================
    const formRegister = document.getElementById('formRegistroEmpresa');
    if (formRegister) {
        initFormAsyncSubmit(formRegister, {
            onSuccess: function (data) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                } else {
                    formRegister.reset();
                    // Resetear campos ocultos compuestos
                    resetComposedFields();
                }
            }
        });
    }

    // ==========================================
    // FORMULARIO: Editar Empresa
    // ==========================================
    const formEdit = document.getElementById('formEditarEmpresa');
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

        // Componer campos compuestos (RIF y teléfono) antes de enviar
        composeFields(form);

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
            console.error('[Empresas] Error en fetch:', error);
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
 * Componer campos compuestos (RIF y teléfono) antes del envío
 * @param {HTMLFormElement} form 
 */
function composeFields(form) {
    // RIF: tipo_rif + numero_rif -> rif_final
    const tipoRif = form.querySelector('#tipo_rif');
    const numeroRif = form.querySelector('#numero_rif');
    const rifFinal = form.querySelector('#rif_final');
    if (tipoRif && numeroRif && rifFinal) {
        rifFinal.value = tipoRif.value + '-' + numeroRif.value;
    }

    // Teléfono: prefijo_telefono + numero_telefono -> telefono_final
    const prefijoTelefono = form.querySelector('#prefijo_telefono');
    const numeroTelefono = form.querySelector('#numero_telefono');
    const telefonoFinal = form.querySelector('#telefono_final');
    if (prefijoTelefono && numeroTelefono && telefonoFinal) {
        telefonoFinal.value = prefijoTelefono.value + '-' + numeroTelefono.value;
    }
}

/**
 * Resetear campos compuestos tras envío exitoso
 */
function resetComposedFields() {
    const forms = document.querySelectorAll('#formRegistroEmpresa, #formEditarEmpresa');
    forms.forEach(form => {
        const rifFinal = form.querySelector('#rif_final');
        const telefonoFinal = form.querySelector('#telefono_final');
        if (rifFinal) rifFinal.value = '';
        if (telefonoFinal) telefonoFinal.value = '';
    });
}

/**
 * Eliminar empresa con confirmación SweetAlert2 (Fetch/AJAX)
 * @param {string} rif - RIF de la empresa a eliminar
 */
async function eliminarEmpresaFetch(rif) {
    const confirmResult = await Swal.fire({
        title: '¿Estás seguro?',
        text: "Esta acción no se puede deshacer. La empresa será eliminada permanentemente.",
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
        const response = await fetch(`/eliminar-empresa/${encodeURIComponent(rif)}`, {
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
                text: data.message || 'Empresa eliminada correctamente.',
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
                text: (data && data.message) || 'No se pudo eliminar la empresa.'
            });
        }
    } catch (error) {
        console.error('[Empresas] Error al eliminar:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'Error de conexión con el servidor.'
        });
    }
}

/**
 * Ver detalle de empresa (Fetch/AJAX)
 * @param {string} rif - RIF de la empresa
 */
async function verEmpresaDetalleFetch(rif) {
    try {
        const response = await fetch(`/api/empresas/${encodeURIComponent(rif)}`, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        const data = await response.json();
        
        if (response.ok && data.success && data.empresa) {
            // Mostrar en modal si existe, sino navegar
            if (typeof window.mostrarDetalleEmpresa === 'function') {
                window.mostrarDetalleEmpresa(data.empresa);
            }
        } else {
            throw new Error(data.message || 'No se pudo obtener el detalle');
        }
    } catch (error) {
        console.error('[Empresas] Error al ver detalle:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'No se pudo obtener el detalle de la empresa.'
        });
    }
}

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.EmpresasForms = {
        initFormAsyncSubmit,
        eliminarEmpresaFetch,
        verEmpresaDetalleFetch,
        composeFields,
        resetComposedFields
    };
}