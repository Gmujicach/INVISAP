# Aceptación

Recorridos completos que validan criterios de aceptación del sistema por módulo.
A diferencia de la suite `tests/ui` (navegador real con Playwright), **las pruebas
de aceptación NO usan navegador ni servidor**: se ejecutan con el cliente de
prueba de Flask (`client`) y `monkeypatch`, por lo que corren directamente con
pytest.

## Contenido

Existen **23 recorridos de aceptación** (uno por módulo funcional más el acceso):

`test_login_acceptance.py` y `test_aceptacion_{auditoria, bitacora, contrataciones,
dashboard, empleados, empresas, evidencias, gravedad, informes, inspecciones,
login, manual, maquinaria, obras, prioridad, proyectos, publicaciones, reportes,
respaldos, roles_permisos, solicitudes, usuarios}.py`.

Cada recorrido simula el flujo del usuario (por ejemplo, iniciar sesión y
consultar un recurso autorizado) y verifica el resultado esperado sin depender
de la implementación interna.

## Ejecución

```powershell
# Todos los recorridos de aceptación
.venv\Scripts\python.exe -m pytest tests\acceptance -v

# Un recorrido puntual
.venv\Scripts\python.exe -m pytest tests\acceptance\test_login_acceptance.py -v
```

Para ejecutar **interfaz (UI) + aceptación** en un solo paso (levantando el
servidor de prueba y exportando `INVISAP_TEST_URL`) usa el orquestador:

```powershell
.venv\Scripts\python.exe run_ui_acceptance.py
```

## Nota de seguridad

El servidor de pruebas debe usar **base de datos y cuentas de prueba**; nunca
apuntes las pruebas de interfaz (UI) ni de carga a producción.