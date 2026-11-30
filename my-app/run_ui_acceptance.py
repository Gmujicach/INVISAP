"""Ejecutor de pruebas de Interfaz (UI) y Aceptación de INVISAP.

Levanta el servidor Flask de prueba (run.py), exporta ``INVISAP_TEST_URL`` y
ejecuta las suites ``tests/ui`` (navegador real con Playwright) y
``tests/acceptance`` (cliente Flask) en una sola invocación.

Requisitos:
- Playwright + Chromium instalados:  python -m playwright install chromium
- Base de datos y cuentas de PRUEBA (nunca producción).

Uso:
    python run_ui_acceptance.py
    python run_ui_acceptance.py tests/ui/test_login_ui.py
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
URL_POR_DEFECTO = "http://127.0.0.1:5600"


def _servidor_listo(url, timeout):
    """Espera hasta que ``GET /login`` responda o se agote el tiempo."""
    fin = time.time() + timeout
    while time.time() < fin:
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/login", timeout=1) as respuesta:
                if respuesta.status < 500:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def main(argv=None):
    """Punto de entrada: inicia servidor, corre pytest y detiene el servidor."""
    parser = argparse.ArgumentParser(description="Corre UI + Acceptance de INVISAP.")
    parser.add_argument("--url", default=os.getenv("INVISAP_TEST_URL", URL_POR_DEFECTO))
    parser.add_argument("--timeout", type=int, default=30, help="Espera de arranque del servidor (s).")
    parser.add_argument("pytest_args", nargs="*", help="Argumentos extra para pytest.")
    args, extra = parser.parse_known_args(argv)

    # INICIO: validaciones previas y aviso de seguridad.
    if not (RAIZ / "run.py").exists():
        print(f"[ERROR] No se encontró run.py en {RAIZ}")
        return 2
    if "127.0.0.1" not in args.url and "localhost" not in args.url:
        print(f"[ADVERTENCIA] {args.url} no es local; usa solo base de datos y cuentas de PRUEBA.")
    # FIN: validaciones previas.

    # INICIO: arranque del servidor de prueba.
    print(f"[INFO] Iniciando servidor de prueba en {args.url} ...")
    entorno = os.environ.copy()
    entorno["INVISAP_TEST_URL"] = args.url
    servidor = subprocess.Popen(
        [sys.executable, "run.py"], cwd=str(RAIZ), env=entorno,
        stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    # FIN: arranque del servidor.

    try:
        # INICIO: espera de disponibilidad y ejecución de pytest.
        if not _servidor_listo(args.url, args.timeout):
            print(f"[ERROR] El servidor no respondió en {args.timeout}s.")
            return 2
        print("[INFO] Servidor listo. Ejecutando UI + Acceptance ...")
        destino = (args.pytest_args + extra) or ["tests/ui", "tests/acceptance"]
        comando = [sys.executable, "-m", "pytest", *destino, "-v"]
        codigo = subprocess.call(comando, cwd=str(RAIZ), env=entorno)
        # FIN: ejecución de pytest.
        return codigo
    finally:
        # INICIO: detención limpia del servidor.
        print("[INFO] Deteniendo servidor de prueba ...")
        servidor.terminate()
        try:
            servidor.wait(timeout=5)
        except subprocess.TimeoutExpired:
            servidor.kill()
        # FIN: detención del servidor.


if __name__ == "__main__":
    sys.exit(main())