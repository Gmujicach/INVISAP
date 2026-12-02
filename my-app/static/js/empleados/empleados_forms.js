/**
 * empleados_forms.js - Manejo de envío asíncrono (Fetch/AJAX) para formularios de Empleados
 * Formularios: Registrar Empleado (formEmpleado) y Actualizar Empleado (formEmpleadoUpdate)
 * Compatible con la estrategia de respuesta dual del controlador (JSON para async, redirect/flash para tradicional)
 */

document.addEventListener('DOMContentLoaded', function () {
    // ==========================================
    // FORMULARIO: Registrar Empleado
    // ==========================================
    const formRegister = document.getElementById('formEmpleado');
    if (formRegister) {
        // Asegurar que el form tenga action correcto
        if (!formRegister.action) {
            formRegister.action = '/empleados/api/create';
        }
        initFormAsyncSubmit(formRegister, {
            onSuccess: function (data) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                } else {
                    formRegister.reset();
                }
            }
        });
    }

    // ==========================================
    // FORMULARIO: Actualizar Empleado
    // ==========================================
    const formUpdate = document.getElementById('formEmpleadoUpdate');
    if (formUpdate) {
        if (!formUpdate.action) {
            formUpdate.action = '/empleados/api/update';
        }
        initFormAsyncSubmit(formUpdate, {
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
            console.error('[Empleados] Error en fetch:', error);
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
 * Eliminar empleado con confirmación SweetAlert2 (Fetch/AJAX)
 * Usado desde el listado (empleados.js) y dashboard
 * @param {number} id_empleado - ID del empleado a desactivar
 */
async function eliminarEmpleadoFetch(id_empleado) {
    const confirmResult = await Swal.fire({
        title: '¿Estás seguro?',
        text: "El empleado será desactivado (borrado lógico) y no aparecerá en el listado activo.",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#dc3545',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Sí, desactivar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
    });

    if (!confirmResult.isConfirmed) return;

    try {
        const response = await fetch(`/empleados/delete/${id_empleado}`, {
            method: 'POST', // El backend acepta GET y POST
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        });

        const data = await response.json();

        if (response.ok && data.success) {
            await Swal.fire({
                icon: 'success',
                title: '¡Éxito!',
                text: data.message || 'Empleado desactivado correctamente.',
                timer: 1500,
                showConfirmButton: false
            });
            // Refrescar listado si existe la función
            if (typeof refrescarListadoEmpleados === 'function') {
                await refrescarListadoEmpleados();
            } else if (data.redirect) {
                window.location.href = data.redirect;
            }
        } else {
            await Swal.fire({
                icon: 'error',
                title: 'Error',
                text: (data && data.message) || 'No se pudo desactivar el empleado.'
            });
        }
    } catch (error) {
        console.error('[Empleados] Error al eliminar:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'Error de conexión con el servidor.'
        });
    }
}

/**
 * Ver detalle de empleado (Fetch/AJAX)
 * @param {number} id_empleado - ID del empleado
 */
async function verEmpleadoDetalleFetch(id_empleado) {
    try {
        const response = await fetch(`/empleados/api/${id_empleado}`, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        const data = await response.json();
        
        if (response.ok && data.success && data.empleado) {
            // Si existe modal de detalle en la página, usarlo
            if (typeof window.mostrarDetalleEmpleado === 'function') {
                window.mostrarDetalleEmpleado(data.empleado);
            } else {
                // Fallback: navegar a página de edición
                window.location.href = `/empleados/edit/${id_empleado}`;
            }
        } else {
            throw new Error(data.message || 'No se pudo obtener el detalle');
        }
    } catch (error) {
        console.error('[Empleados] Error al ver detalle:', error);
        await Swal.fire({
            icon: 'error',
            title: 'Error',
            text: 'No se pudo obtener el detalle del empleado.'
        });
    }
}

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.EmpleadosForms = {
        initFormAsyncSubmit,
        eliminarEmpleadoFetch,
        verEmpleadoDetalleFetch
    };
}