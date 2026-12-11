@echo off
REM Evita mostrar cada comando mientras se ejecuta el archivo.
REM Activa la expansion retardada para leer variables actualizadas.
setlocal EnableDelayedExpansion
title INVISAP - Servidor Flask

REM ============================================================
REM CONFIGURACION PARA CADA COMPUTADORA
REM Cambia la siguiente ruta por la carpeta donde esta el proyecto
REM en tu computadora. Debe ser la carpeta que contiene run.py,
REM requirements.txt y donde se creara o ya existe .venv.
REM Ejemplo: set "project_dir=C:\mis-proyectos\INVISAP\my-app"
REM Este archivo .bat puede estar en otra carpeta, como el Escritorio.
REM Si la ruta configurada no contiene run.py, se usa la carpeta
REM donde esta este archivo .bat.
REM ============================================================

REM ============================================================
REM Modifica esta ruta a la carpeta donde esta tu proyecto en tu computadora.
REM No toques nada mas en este archivo si no sabes lo que haces :)
REM ============================================================
set "project_dir=D:\laragon\www\INVISAP\my-app"
set "exit_code=0"

REM Si la ruta configurada no contiene run.py, se intenta con la carpeta del .bat.
if exist "%project_dir%\run.py" goto :project_dir_ok
set "project_dir=%~dp0"
:project_dir_ok
if exist "%project_dir%\run.py" goto :project_found
echo ERROR: No se encontro run.py en "%project_dir%".
echo Revisa la variable project_dir al inicio de este archivo.
set "exit_code=1"
goto :salir

:project_found
REM Cambia la carpeta de trabajo al proyecto, tambien si cambia de unidad.
cd /d "%project_dir%"
echo Carpeta del proyecto:
echo %CD%
echo.

REM Busca Python en PATH y, si no esta, intenta con el lanzador py.
set "PYTHON_CMD=python"
python --version >nul 2>&1
if not errorlevel 1 goto :python_ok
set "PYTHON_CMD=py"
py --version >nul 2>&1
if not errorlevel 1 goto :python_ok
echo ERROR: No se encontro Python instalado.
echo Instala Python desde python.org y marca la opcion de agregarlo al PATH.
set "exit_code=1"
goto :salir

:python_ok
REM Crea .venv dentro de la carpeta del proyecto si todavia no existe.
if exist ".venv\Scripts\python.exe" goto :venv_ok
echo No se encontro el entorno virtual. Creandolo en %CD%\.venv, esto puede tardar...
%PYTHON_CMD% -m venv .venv
if not errorlevel 1 goto :venv_ok
echo ERROR: No se pudo crear el entorno virtual.
set "exit_code=1"
goto :salir

:venv_ok
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto :deps
echo ERROR: No se encontro el interprete del entorno virtual en "%PY%".
echo Borra la carpeta .venv y vuelve a ejecutar este archivo.
set "exit_code=1"
goto :salir

:deps
REM Las dependencias se verifican e instalan en TODAS las ejecuciones.
REM Asi tambien se reparan entornos ya creados pero incompletos,
REM por ejemplo si falto algun paquete al crearlos la primera vez.
if exist "requirements.txt" goto :req_prepare
echo ERROR: No se encontro requirements.txt.
set "exit_code=1"
goto :salir

:req_prepare
echo Verificando dependencias del proyecto. La primera vez puede tardar unos minutos...
REM requirements.txt puede estar guardado en UTF-16 si se regenera con PowerShell.
REM Se convierte temporalmente a UTF-8 sin modificar el original.
REM ReadAllText sin encoding detecta el BOM del archivo automaticamente.
set "req_temp=%TEMP%\invisap-requirements.txt"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$content = [IO.File]::ReadAllText('requirements.txt'); [IO.File]::WriteAllText('!req_temp!', $content, [Text.UTF8Encoding]::new($false))"
if not errorlevel 1 goto :pip_install
echo ERROR: No se pudo preparar el archivo de dependencias para pip.
set "exit_code=1"
goto :salir

:pip_install
REM Instala los paquetes enumerados en el archivo temporal dentro del entorno virtual.
"%PY%" -m pip install --disable-pip-version-check -r "!req_temp!"
set "exit_code=!ERRORLEVEL!"
del "!req_temp!" >nul 2>&1
if "!exit_code!"=="0" goto :run_server
echo ERROR: No se pudieron instalar las dependencias del proyecto.
goto :salir

:run_server
REM Inicia la aplicacion Flask usando directamente el python del .venv,
REM sin depender de activate.bat ni de que el PATH sea correcto.
REM La salida sin buffer permite ver los logs inmediatamente.
echo.
echo Iniciando el servidor Flask en http://localhost:5600
echo Para detenerlo, cierra esta ventana o pulsa Ctrl+C.
echo.
set "FLASK_DEBUG=1"
"%PY%" -u run.py
set "exit_code=!ERRORLEVEL!"
if "!exit_code!"=="0" goto :salir
echo.
echo El servidor termino con un error, codigo !exit_code!.
echo Revisa el mensaje de error mostrado arriba.
goto :salir

:salir
REM Pausa siempre antes de cerrar, para que cualquier error se pueda
REM leer aunque el archivo se haya ejecutado con doble clic.
pause
exit /b !exit_code!
