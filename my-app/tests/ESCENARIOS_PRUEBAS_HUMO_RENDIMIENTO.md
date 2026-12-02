# Escenarios de prueba — Humo y Rendimiento (INVISAP)

Sistema: **INVISAP** · Fecha: 2026-11-30 · Alcance: 20 módulos funcionales.

Este documento define los **escenarios de prueba** de humo (smoke) y de
rendimiento (Locust) derivados de los requisitos funcionales del sistema y de la
Matriz de Trazabilidad. Complementa las suites ejecutables ya presentes en
`tests/smoke` y `tests/performance`; no las sustituye. Cada escenario indica su
identificador, el requisito que cubre, precondiciones, pasos, resultado esperado
y el archivo/ejecutor con el que se automatiza.

> Los umbrales de rendimiento (tiempos máximos, % de fallos aceptable) deben
> acordarse con el tutor/comunidad. Aquí se declaran como criterios propuestos,
> no como valores arbitrarios de aprobación.

---

## 1. Convenciones

| Prefijo | Tipo | Ejecutor |
|---|---|---|
| `HU-###` | Escenario de humo | `python -m pytest tests\smoke\test_humo_<modulo>.py` |
| `RE-###` | Escenario de rendimiento | `python tests\performance\run_performance.py --module <modulo> --profile <perfil>` |

Perfiles de carga (`tests/performance/run_performance.py`):

| Perfil | Usuarios | Spawn rate | Duración | Uso |
|---|---:|---:|---|---|
| `quick` | 1 | 1 | 5 s | Verificación de conectividad |
| `baseline` | 5 | 1 | 30 s | Carga de referencia |
| `stress` | 20 | 5 | 60 s | Estrés (entorno aislado) |
| `spike` | 30 | 30 | 30 s | Pico de concurrencia (entorno aislado) |

Precondiciones generales:

1. Aplicación iniciada en un entorno de **pruebas** (`python run.py`, puerto 5600).
2. Base de datos de pruebas con datos mínimos por módulo (no producción).
3. Para rutas protegidas, configurar `INVISAP_PERF_SESSION_COOKIE` con cookie de
   una cuenta de pruebas; sin ella las rutas responden 401/403 o redirigen.
4. IDs/RIF/código de prueba definidos en `tests/performance/README.md`
   (`INVISAP_PERF_*`).
5. No ejecutar `stress`/`spike` contra producción.

Criterios de aceptación propuestos (rendimiento):

- Fallos HTTP = 0 en `quick` y `baseline`.
- P95 de respuesta ≤ 500 ms en `baseline` (ajustable por el tutor).
- Req/s estable, sin degradación sostenida entre muestras.
- 401/403 no cuenta como medición autenticada: se corrige la sesión y se repite.

---

## 2. Escenarios de humo (HU)

Objetivo: confirmar que la ruta principal de cada módulo responde sin error
interno (no 404/500). Un 302 de acceso se considera válido para humo.

| ID | Módulo | Requisito funcional | Ruta | Resultado esperado |
|---|---|---|---|---|
| HU-001 | Solicitudes | CRUD + actualizar estatus | `/lista-de-solicitudes` | HTTP 200/302, sin 404/500 |
| HU-002 | Gravedad de Obra | Gestión de gravedad | `/gestionar-gravedad` | HTTP 200/302 |
| HU-003 | Prioridad (IA) | Priorización automática | `/gestionar-prioridad` | HTTP 200/302 |
| HU-004 | Proyectos | Gestión de proyectos | `/gestionar-proyectos` | HTTP 200/302 |
| HU-005 | Maquinaria | CRUD + borrado lógico | `/maquinaria` | HTTP 200/302 |
| HU-006 | Contratación | Contrataciones + empresas | `/contrataciones` | HTTP 200/302 |
| HU-007 | Empresa | Empresas + requisitos legales | `/lista-empresas` | HTTP 200/302 |
| HU-008 | Obras | Gestión de obras | `/gestionar-obras` | HTTP 200/302 |
| HU-009 | Empleados | CRUD + borrado lógico + dashboard | `/empleados/` | HTTP 200/302 |
| HU-010 | Inspecciones | Inspecciones + validación | `/inspecciones/` | HTTP 200/302 |
| HU-011 | Evidencias | Carga múltiple de evidencias | `/evidencias/listar` | HTTP 200/302 |
| HU-012 | Informe de Avance | Informes de avance de obra | `/inf_avance_obra` | HTTP 200/302 |
| HU-013 | Publicaciones | Publicaciones | `/lista-publicaciones` | HTTP 200/302 |
| HU-014 | Reportes PDF | Exportación PDF | `/reportes/reporte-pdf` | HTTP 200/302 |
| HU-015 | Reportes Excel | Exportación Excel | `/reportes/reporte-excel` | HTTP 200/302 |
| HU-016 | Reportes Estadísticos | 3 gráficos Chart.js | `/reportes/reporte-estadistico` | HTTP 200/302 |
| HU-017 | Usuarios | Alta y perfil de usuario | `/users` | HTTP 200/302 |
| HU-018 | Permisos por Rol | Roles, módulos y permisos CRUD | `/gestionar-permisos` | HTTP 200/302 |
| HU-019 | Administración de Respaldos | Respaldo/restauración (mysqldump) | `/respaldo/` | HTTP 200/302 |
| HU-020 | Bitácora | Auditoría de acciones | `/bitacora` | HTTP 200/302 |
| HU-021 | Login (transversal) | Autenticación + OTP + reCAPTCHA | `/login` | HTTP 200 |

Automatización: `tests/smoke/smoke_routes.py` (`SMOKE_ROUTES`) y
`tests/smoke/run_all_smoke.py` (corre los 20 módulos).

---

## 3. Escenarios de rendimiento (RE)

Objetivo: medir disponibilidad y tiempo de respuesta de la ruta de lectura de
cada módulo bajo carga concurrente. Solo lectura; no genera/modifica registros.

| ID | Módulo | Endpoint evaluado | Perfil ref. | Métricas | Criterio |
|---|---|---|---|---|---|
| RE-001 | Solicitudes | `/api/obtener-solicitudes-json` | baseline | req/s, P95, fallos | 0 fallos, P95 ≤ 500 ms |
| RE-002 | Gravedad de Obra | `/api/gravedad/listar` | baseline | ídem | ídem |
| RE-003 | Prioridad | `/api/prioridad/listar` | baseline | ídem | ídem |
| RE-004 | Proyectos | `/api/proyecto/validar-codigo/<código>` | baseline | ídem | ídem |
| RE-005 | Maquinaria | `/api/maquinaria/listar` | baseline | ídem | ídem |
| RE-006 | Contratación | `/api/obtener-empresas-json` | baseline | ídem | ídem |
| RE-007 | Empresa | `/api/empresas/<RIF>` | baseline | ídem | ídem |
| RE-008 | Obras | `/api/obra/estados` | baseline | ídem | ídem |
| RE-009 | Empleados | `/empleados/api/listar-json` | baseline | ídem | ídem |
| RE-010 | Inspecciones | `/inspecciones/api/inspectores/listar` | baseline | ídem | ídem |
| RE-011 | Evidencias | `/api/evidencias/validar/<id>` | baseline | ídem | ídem |
| RE-012 | Informe de Avance | `/api/informes/listar-json` | baseline | ídem | ídem |
| RE-013 | Publicaciones | `/api/publicaciones/validar-informe/<id>` | baseline | ídem | ídem |
| RE-014 | Reportes PDF | `/reportes/reporte-pdf` (formulario GET) | baseline | ídem | ídem |
| RE-015 | Reportes Excel | `/reportes/reporte-excel` (formulario GET) | baseline | ídem | ídem |
| RE-016 | Reportes Estadísticos | `/reporte-estadistico/data` | baseline | ídem | ídem |
| RE-017 | Usuarios | `/api/users/<id>` | baseline | ídem | ídem |
| RE-018 | Permisos por Rol | `/api/seguridad/permisos/obtener/<id_rol>` | baseline | ídem | ídem |
| RE-019 | Administración de Respaldos | `/respaldo/api/listar-json` | baseline | ídem | ídem |
| RE-020 | Bitácora | `/api/obtener-bitacora-json` | baseline | ídem | ídem |

Ejecución secuencial de referencia:

```powershell
python tests\performance\run_performance.py --all --profile quick
python tests\performance\run_performance.py --all --profile baseline
```

Cada ejecución agrega métricas a `tests/performance/results/bitacora_rendimiento.csv`
y actualiza la tabla de `CAPITULO_IV_INVISAP.md`.

---

## 4. Matriz de trazabilidad (requisito → escenario)

| # | Módulo | Requisito funcional | Humo | Rendimiento |
|---|---|---|---|---|
| 1 | Solicitudes | CRUD + estatus | HU-001 | RE-001 |
| 2 | Gravedad de Obra | Gestión de gravedad | HU-002 | RE-002 |
| 3 | Prioridad (IA) | Priorización automática | HU-003 | RE-003 |
| 4 | Proyectos | Gestión de proyectos | HU-004 | RE-004 |
| 5 | Maquinaria | CRUD + borrado lógico | HU-005 | RE-005 |
| 6 | Contratación | Contrataciones + empresas | HU-006 | RE-006 |
| 7 | Empresa | Empresas + requisitos legales | HU-007 | RE-007 |
| 8 | Obras | Gestión de obras | HU-008 | RE-008 |
| 9 | Empleados | CRUD + dashboard | HU-009 | RE-009 |
| 10 | Inspecciones | Inspecciones + validación | HU-010 | RE-010 |
| 11 | Evidencias | Carga múltiple | HU-011 | RE-011 |
| 12 | Informe de Avance | Informes de avance | HU-012 | RE-012 |
| 13 | Publicaciones | Publicaciones | HU-013 | RE-013 |
| 14 | Reportes PDF | Exportación PDF | HU-014 | RE-014 |
| 15 | Reportes Excel | Exportación Excel | HU-015 | RE-015 |
| 16 | Reportes Estadísticos | 3 gráficos | HU-016 | RE-016 |
| 17 | Usuarios | Alta y perfil | HU-017 | RE-017 |
| 18 | Permisos por Rol | Roles/permisos CRUD | HU-018 | RE-018 |
| 19 | Respaldos | Respaldo/restauración | HU-019 | RE-019 |
| 20 | Bitácora | Auditoría | HU-020 | RE-020 |
| T | Login | Autenticación + OTP | HU-021 | — |

---

## 5. Procedimiento de ejecución y evidencia

1. Preparar entorno de pruebas y datos mínimos (sección 1).
2. Ejecutar humo: `python tests\smoke\run_all_smoke.py`. Consola muestra
   `GET <ruta> -> HTTP <código>` por módulo; 404/500 = fallo.
3. Ejecutar rendimiento: `python tests\performance\run_performance.py --all --profile baseline`.
4. Revisar `results\bitacora_rendimiento.csv` y la tabla del Capítulo IV.
5. Registrar evidencia sin cookies ni secretos. Un resultado omitido o con
   401/403 no es aprobado.
6. Investigar fallos/P95 altos (SQL, índices, pool de conexiones, red, CPU/memoria)
   antes de subir concurrencia.