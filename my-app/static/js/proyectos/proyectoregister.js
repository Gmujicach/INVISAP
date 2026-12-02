document.addEventListener("DOMContentLoaded", function () {
    const formulario = document.getElementById("formRegistrarProyecto");
    if (!formulario) return;

    const solicitudId = document.getElementById("solicitud_id_p");
    const errorSolicitudDiv = document.getElementById("solicitud_error_message");
    const fechaPlan = document.getElementById("fecha_p");
    const observaciones = document.getElementById("observaciones");
    const computos = document.getElementById("computos_p");
    const estimacion = document.getElementById("estimacion_p");
    const codigoProyecto = document.getElementById("Codigo_p");


    function marcarInvalido(input, mensaje) {
        if (!input) return;
        input.classList.remove("is-valid");
        input.classList.add("is-invalid");

        let contenedorPadre = input.parentElement;
        if (contenedorPadre.classList.contains("input-group")) {
            contenedorPadre = contenedorPadre.parentElement;
        }

        let feedback = contenedorPadre.querySelector(".invalid-feedback");
        if (!feedback) {
            feedback = document.createElement("div");
            feedback.className = "invalid-feedback d-block";
            contenedorPadre.appendChild(feedback);
        }
        feedback.innerText = mensaje;
    }

    function marcarValido(input) {
        if (!input) return;
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");

        let contenedorPadre = input.parentElement;
        if (contenedorPadre.classList.contains("input-group")) {
            contenedorPadre = contenedorPadre.parentElement;
        }

        const feedback = contenedorPadre.querySelector(".invalid-feedback");
        if (feedback) feedback.remove();
    }

    
    if (estimacion) {
        estimacion.addEventListener("input", function () {
            let valor = estimacion.value.replace(/\D/g, "");
            if (valor === "") {
                estimacion.value = "";
                return;
            }
            let entero = parseInt(valor, 10);
            if (isNaN(entero)) {
                estimacion.value = "";
                return;
            }
            let opciones = { minimumFractionDigits: 2, maximumFractionDigits: 2 };
            estimacion.value = (entero / 100).toLocaleString("de-DE", opciones);
            marcarValido(estimacion);
        });
    }

    
    if (observaciones) {
        const countSpan = document.getElementById("count_observaciones");
        observaciones.addEventListener("input", function () {
            if (countSpan) countSpan.textContent = observaciones.value.length;
            if (observaciones.value.trim().length >= 10) {
                marcarValido(observaciones);
            } else {
                marcarInvalido(observaciones, "La descripción técnica debe tener al menos 10 caracteres.");
            }
        });
        if (countSpan) countSpan.textContent = observaciones.value.length;
    }
    if (codigoProyecto) {
        codigoProyecto.addEventListener("input", function () {
          
            let valor = codigoProyecto.value.toUpperCase().replace(/[^A-Z0-9]/g, "");
           
            if (valor.length > 3) {
                valor = valor.slice(0, 3) + "-" + valor.slice(3);
            }
            
          
            codigoProyecto.value = valor;

         
            if (codigoProyecto.value.trim().length >= 5) {
                marcarValido(codigoProyecto);
            } else {
           
                marcarInvalido(codigoProyecto, "El formato debe comenzar con 3 letras seguido de un guion y el número (Ej: PRY-001).");
            }
        });
        codigoProyecto.addEventListener("keydown", function (e) {
            if (e.key === "Backspace" && codigoProyecto.value.length === 5) {
                
                codigoProyecto.value = codigoProyecto.value.replace("-", "");
            }
        });
    }

    formulario.addEventListener("submit", function (e) {
        e.preventDefault();
        let tieneErrores = false;

        if (solicitudId && !solicitudId.value) {
            if (errorSolicitudDiv) errorSolicitudDiv.classList.remove("d-none");
            tieneErrores = true;
        } else {
            if (errorSolicitudDiv) errorSolicitudDiv.classList.add("d-none");
        }

        if (fechaPlan && !fechaPlan.value) {
            marcarInvalido(fechaPlan, "Debe seleccionar una fecha de planificación.");
            tieneErrores = true;
        } else if (fechaPlan) {
            marcarValido(fechaPlan);
        }

        if (observaciones && observaciones.value.trim().length < 10) {
            marcarInvalido(observaciones, "La descripción técnica debe tener al menos 10 caracteres.");
            tieneErrores = true;
        } else if (observaciones) {
            marcarValido(observaciones);
        }

        const maquinaria = document.getElementById("maquinaria_p");
        if (maquinaria && (!maquinaria.value || maquinaria.value === "")) {
            marcarInvalido(maquinaria, "Debe seleccionar una maquinaria.");
            tieneErrores = true;
        } else if (maquinaria) {
            marcarValido(maquinaria);
        }

        if (codigoProyecto && codigoProyecto.value.trim() === "") {
            marcarInvalido(codigoProyecto, "El código del proyecto es obligatorio (Ej: PRY-001).");
            tieneErrores = true;
        } else if (codigoProyecto && codigoProyecto.value.trim().length < 5) {
            marcarInvalido(codigoProyecto, "El formato debe comenzar con 3 letras seguido de un guion y el número (Ej: PRY-001).");
            tieneErrores = true;
        }

        if (tieneErrores) {
            const primerError = formulario.querySelector(".is-invalid");
            if (primerError) primerError.focus();
            return false;
        } else {
            return true;
        }
    });
});

function confirmarEliminacion(elemento) {
    const url = elemento.getAttribute('data-delete-url');
    const id = elemento.getAttribute('data-id');
    
    Swal.fire({
        title: '¿Estás seguro?',
        text: "¡No podrás revertir esta acción!",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#d33',
        cancelButtonColor: '#3085d6',
        confirmButtonText: 'Sí, eliminar',
        cancelButtonText: 'Cancelar'
    }).then((result) => {
        if (result.isConfirmed) {
            fetch(url, { method: 'POST' })
                .then(function(response) { return response.json(); })
                .then(function(data) {
                    if (data && data.status === 'success') {
                        Swal.fire({
                            icon: 'success',
                            title: '¡Éxito!',
                            text: data.message || 'Eliminado correctamente.',
                            timer: 1500,
                            showConfirmButton: false
                        });
                        var row = document.querySelector(`tr[data-id-proyecto="${id}"]`);
                        if (row) {
                            row.style.transition = 'opacity 0.4s';
                            row.style.opacity = '0';
                            setTimeout(function() { row.remove(); }, 400);
                        } else if (window.INVISAP_AJAX) {
                            window.INVISAP_AJAX.refrescarListadoActual('tablaProyectos', { origen: 'proyectos' });
                        } else {
                            console.error('No se pudo actualizar la tabla de proyectos: el refresco AJAX no esta disponible.');
                        }
                    } else {
                        Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: (data && data.message) || 'No se pudo eliminar.'
                        });
                    }
                })
                .catch(function() {
                    Swal.fire({
                        icon: 'error',
                        title: 'Error',
                        text: 'Error de conexión con el servidor.'
                    });
                });
        }
    });
}
