#!/usr/bin/env bash
# ============================================================
# INVISAP - INSTALADOR Y PANEL DE CONTROL PARA ZORIN OS
# Zorin OS 18.x / Ubuntu 24.04 LTS - x86_64
#
# Integra:
#   - Instalación de Python y entorno virtual.
#   - requirements-actualizado.txt (preferido) o requirements.txt.
#   - Compatibilidad con requirements UTF-8, UTF-8 BOM y UTF-16.
#   - MySQL Community Server 9.7.1 desde Bundle DEB local.
#   - Compatibilidad automática con llaves foráneas e índices en MySQL 9.x.
#   - Saneamiento de vistas (DEFINER -> INVOKER) y actualización del trigger
#     `trg_cambiar_estatus_solicitud` sin reimportar bases existentes.
#   - Limpieza automática de importaciones incompletas previas.
#   - Importación protegida de invilara e invilara_seguridad.
#   - Gunicorn sobre 127.0.0.1.
#   - Permisos configurados para edición directa en VS Code / editor del sistema.
#   - Panel manual: iniciar, detener, reiniciar, estado y logs.
#
# No crea un servicio systemd para INVISAP.
# MySQL queda deshabilitado para el arranque automático.
# No abre puertos ni expone la aplicación a la red.
# ============================================================

set -Eeuo pipefail
set +H
umask 027

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; CYAN='\033[0;36m'; NC='\033[0m'

REPO_URL="https://github.com/Gmujicach/INVISAP.git"
MYSQL_VERSION="9.7.1"
MYSQL_BUNDLE="mysql-server_${MYSQL_VERSION}-1ubuntu24.04_amd64.deb-bundle.tar"
MYSQL_DATA="/var/lib/mysql"
MYSQL_CNF="/root/.config/invisap/mysql-client.cnf"
MYSQL_SERVER_CONF="/etc/mysql/mysql.conf.d/99-invisap.cnf"

INSTALL_ROOT=""
APP_ROOT=""
APP_DIR=""
VENV_DIR=""
DB_USER="invisap"
DB_PASSWORD=""
MYSQL_ROOT_PASSWORD=""
MYSQL_ROOT_OLD_PASSWORD=""
DB_MAIN="invilara"
DB_SECURITY="invilara_seguridad"
APP_PORT="5600"
APP_SYSTEM_NAME="INVISAP"
MAIL_USERNAME=""
MAIL_PASSWORD=""
MAIL_CONFIGURED="no"
PYTHON_BIN=""
REQUIREMENTS_FILE=""
ADMIN_USER=""
APP_GROUP="www-data"

START_SCRIPT="/usr/local/bin/invisap-start"
STOP_SCRIPT="/usr/local/bin/invisap-stop"
STATUS_SCRIPT="/usr/local/bin/invisap-status"
LOGS_SCRIPT="/usr/local/bin/invisap-logs"
PANEL_SCRIPT="/usr/local/bin/invisap"
MYSQL_PID_DIR="/run/invisap"
MYSQL_PID_FILE="${MYSQL_PID_DIR}/gunicorn.pid"
LOG_FILE=""
ACCESS_LOG=""
GUNICORN_CONF=""

msg(){ printf "${GREEN}[OK]${NC} %s\n" "$*"; }
info(){ printf "${BLUE}[INFO]${NC} %s\n" "$*"; }
warn(){ printf "${YELLOW}[AVISO]${NC} %s\n" "$*"; }
fail(){ printf "${RED}[ERROR]${NC} %s\n" "$*" >&2; }
die(){ fail "$*"; exit 1; }

error_handler(){
    local code=$?
    trap - ERR
    echo
    fail "La instalación terminó con un error (código ${code})."
    [[ -n "${APP_ROOT:-}" ]] && echo "Directorio: ${APP_ROOT}"
    echo "Diagnóstico MySQL: sudo systemctl status mysql"
    echo "Registro MySQL: sudo journalctl -u mysql -n 100 --no-pager"
    [[ -n "${LOG_FILE:-}" ]] && echo "Registro INVISAP: sudo tail -n 100 '${LOG_FILE}'"
    echo "Panel: sudo ${PANEL_SCRIPT}"
    exit "$code"
}
trap error_handler ERR

require_root(){
    [[ "$EUID" -eq 0 ]] || die "Ejecuta el instalador con sudo: sudo bash instalador-invisap-unificado.sh"
}

check_platform(){
    [[ -r /etc/os-release ]] || die "No se encontró /etc/os-release."
    # shellcheck disable=SC1091
    source /etc/os-release
    [[ "$(uname -m)" == "x86_64" ]] || die "El Bundle MySQL configurado requiere arquitectura x86_64."
    if [[ "${ID:-}" != "zorin" || "${VERSION_ID:-}" != 18* ]]; then
        warn "El instalador fue preparado para Zorin OS 18.x."
        read -r -p "¿Continuar en ${PRETTY_NAME:-este sistema}? [s/N]: " ans
        if [[ ! "$ans" =~ ^[sS]$ ]]; then
            exit 0
        fi
    fi
    if [[ "${UBUNTU_CODENAME:-}" != "noble" && "${VERSION_CODENAME:-}" != "noble" ]]; then
        warn "El sistema no declara Ubuntu 24.04 (noble) como base. El Bundle DEB podría no ser compatible."
    fi
    msg "Sistema detectado: ${PRETTY_NAME:-desconocido} ($(uname -m))."
}

valid_mysql_name(){
    [[ "$1" =~ ^[a-zA-Z][a-zA-Z0-9_]{0,63}$ ]]
}

ask_configuration(){
    local value confirm
    clear 2>/dev/null || true
    echo -e "${CYAN}============================================================${NC}"
    echo "             CONFIGURACIÓN DE INVISAP"
    echo -e "${CYAN}============================================================${NC}"
    echo

    while true; do
        read -r -p "Directorio base de instalación [/var/www]: " value
        INSTALL_ROOT="${value:-/var/www}"
        if [[ "$INSTALL_ROOT" == /* && "$INSTALL_ROOT" != "/" ]]; then
            break
        fi
        warn "Introduce una ruta absoluta distinta de /."
    done
    INSTALL_ROOT="${INSTALL_ROOT%/}"
    APP_ROOT="${INSTALL_ROOT}/invisap"
    APP_DIR="${APP_ROOT}/my-app"
    VENV_DIR="${APP_DIR}/.venv"
    LOG_FILE="${APP_ROOT}/invisap.log"
    ACCESS_LOG="${APP_ROOT}/invisap-access.log"
    GUNICORN_CONF="${APP_DIR}/invisap_gunicorn_conf.py"

    read -r -p "Nombre del sistema [INVISAP]: " value
    APP_SYSTEM_NAME="${value:-INVISAP}"

    while true; do
        read -r -p "Usuario MySQL [invisap]: " value
        DB_USER="${value:-invisap}"
        if [[ "$DB_USER" =~ ^[a-zA-Z][a-zA-Z0-9_]{0,31}$ ]]; then
            break
        fi
        warn "El usuario debe comenzar con una letra y contener solo letras, números o _ (máximo 32)."
    done

    while true; do
        read -r -s -p "Contraseña del usuario MySQL (mínimo 8 caracteres): " DB_PASSWORD; echo
        read -r -s -p "Repite la contraseña: " confirm; echo
        if (( ${#DB_PASSWORD} < 8 )); then
            warn "La contraseña debe tener al menos 8 caracteres."
        elif [[ "$DB_PASSWORD" =~ [[:space:]] ]]; then
            warn "Por compatibilidad con el cargador .env del proyecto, la contraseña no debe contener espacios ni saltos de línea."
        elif [[ "$DB_PASSWORD" != "$confirm" ]]; then
            warn "Las contraseñas no coinciden."
        else
            break
        fi
    done
    unset confirm

    while true; do
        read -r -p "Base de datos principal [invilara]: " value
        DB_MAIN="${value:-invilara}"
        if valid_mysql_name "$DB_MAIN"; then
            break
        fi
        warn "Nombre no válido."
    done
    while true; do
        read -r -p "Base de datos de seguridad [invilara_seguridad]: " value
        DB_SECURITY="${value:-invilara_seguridad}"
        if valid_mysql_name "$DB_SECURITY"; then
            break
        fi
        warn "Nombre no válido."
    done
    [[ "$DB_MAIN" != "$DB_SECURITY" ]] || die "Las dos bases de datos deben tener nombres diferentes."

    while true; do
        read -r -p "Puerto local de INVISAP [5600]: " value
        APP_PORT="${value:-5600}"
        if [[ "$APP_PORT" =~ ^[0-9]+$ ]] && (( APP_PORT >= 1024 && APP_PORT <= 65535 )); then
            break
        fi
        warn "Introduce un puerto entre 1024 y 65535."
    done

    read -r -p "¿Configurar correo Gmail ahora? [s/N]: " value
    if [[ "$value" =~ ^[sS]$ ]]; then
        MAIL_CONFIGURED="yes"
        read -r -p "Correo Gmail: " MAIL_USERNAME
        [[ -n "$MAIL_USERNAME" ]] || die "El correo no puede estar vacío."
        read -r -s -p "Contraseña de aplicación Gmail: " MAIL_PASSWORD; echo
        [[ -n "$MAIL_PASSWORD" ]] || die "La contraseña de aplicación no puede estar vacía."
    fi

    echo
    echo "Resumen:"
    echo "  Aplicación: ${APP_SYSTEM_NAME}"
    echo "  Ruta:       ${APP_ROOT}"
    echo "  MySQL:      ${MYSQL_VERSION}"
    echo "  Usuario BD: ${DB_USER}"
    echo "  Bases:      ${DB_MAIN} / ${DB_SECURITY}"
    echo "  Puerto:     127.0.0.1:${APP_PORT}"
    echo
    read -r -p "¿La configuración es correcta? [S/n]: " value
    if [[ "$value" =~ ^[nN]$ ]]; then
        ask_configuration
    fi
}

install_os_packages(){
    info "Actualizando repositorios e instalando dependencias del sistema..."
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y \
        git curl ca-certificates gnupg tar xz-utils sudo \
        python3 python3-venv python3-pip python3-dev \
        build-essential pkg-config openssl \
        libaio1t64 libncurses6 libnuma1 libssl3t64 libmecab2

    PYTHON_BIN="$(command -v python3)"
    [[ -n "$PYTHON_BIN" ]] || die "Python 3 no quedó instalado."
    msg "Python disponible: $("$PYTHON_BIN" --version 2>&1)"
}

find_mysql_bundle(){
    local script_dir
    script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
    if [[ -f "${script_dir}/${MYSQL_BUNDLE}" ]]; then
        printf '%s\n' "${script_dir}/${MYSQL_BUNDLE}"
    elif [[ -f "./${MYSQL_BUNDLE}" ]]; then
        printf '%s\n' "./${MYSQL_BUNDLE}"
    else
        return 1
    fi
}

install_mysql(){
    local bundle current version extract_dir
    info "Comprobando MySQL Community Server ${MYSQL_VERSION}..."

    if command -v mysql >/dev/null 2>&1 && systemctl cat mysql.service >/dev/null 2>&1; then
        current="$(mysql --version 2>/dev/null || true)"
        if [[ "$current" == *"Ver ${MYSQL_VERSION}"* ]]; then
            msg "MySQL ${MYSQL_VERSION} ya está instalado; se conservarán sus datos."
        else
            die "Se detectó MySQL instalado (${current}). No se hará una sustitución o downgrade automático. Respalda y migra MySQL manualmente antes de continuar."
        fi
    else
        bundle="$(find_mysql_bundle)" || die "No se encontró ${MYSQL_BUNDLE}. Coloca el Bundle junto a este instalador."
        extract_dir="$(mktemp -d /tmp/invisap-mysql.XXXXXX)"
        info "Extrayendo Bundle MySQL..."
        tar -xf "$bundle" -C "$extract_dir"
        compgen -G "${extract_dir}/*.deb" >/dev/null || die "El Bundle no contiene paquetes DEB."
        export DEBIAN_FRONTEND=noninteractive
        printf '%s\n' \
            "mysql-community-server mysql-community-server/root-pass password " \
            "mysql-community-server mysql-community-server/re-root-pass password " \
            | debconf-set-selections
        dpkg -i "${extract_dir}"/*.deb || true
        apt-get install -f -y
        rm -rf "$extract_dir"
    fi

    command -v mysql >/dev/null 2>&1 || die "El cliente mysql no quedó instalado."
    systemctl cat mysql.service >/dev/null 2>&1 || die "No existe mysql.service."
    version="$(mysqld --version 2>/dev/null || mysql --version)"
    [[ "$version" == *"${MYSQL_VERSION}"* ]] || die "La versión instalada no es ${MYSQL_VERSION}: ${version}"

    configure_mysql_server
    systemctl daemon-reload
    systemctl disable mysql >/dev/null 2>&1 || true

    if ! systemctl is-active --quiet mysql; then
        info "Iniciando MySQL temporalmente para configurar las bases de datos..."
        systemctl start mysql
    fi
    wait_for_mysql_socket
    configure_mysql_credentials
    msg "MySQL ${MYSQL_VERSION} está instalado y configurado."
}

configure_mysql_server(){
    local ram_mb pool
    ram_mb="$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)"
    if (( ram_mb <= 4096 )); then pool="256M"
    elif (( ram_mb <= 8192 )); then pool="512M"
    else pool="1G"; fi

    install -d -m 755 /etc/mysql/mysql.conf.d
    cat > "$MYSQL_SERVER_CONF" <<EOF
[mysqld]
bind-address=127.0.0.1
mysqlx-bind-address=127.0.0.1
datadir=${MYSQL_DATA}

# Compatibilidad con esquemas exportados desde MySQL 8.0 / MariaDB
restrict-fk-on-non-standard-key=OFF

# Durabilidad y recuperación conservadora ante apagados inesperados.
innodb_flush_log_at_trx_commit=1
sync_binlog=1
innodb_doublewrite=ON
innodb_fast_shutdown=1

# Ajustes moderados de memoria para equipos pequeños y medianos.
innodb_buffer_pool_size=${pool}
max_connections=50
tmp_table_size=32M
max_heap_table_size=32M
EOF
    chmod 644 "$MYSQL_SERVER_CONF"
    chown root:root "$MYSQL_SERVER_CONF"
    install -d -o mysql -g mysql -m 750 "$MYSQL_DATA"

    if ! mysqld --validate-config >/dev/null 2>&1; then
        rm -f "$MYSQL_SERVER_CONF"
        die "La configuración de MySQL no superó mysqld --validate-config."
    fi
    msg "Configuración MySQL local y memoria ajustada (${pool} de buffer pool)."
}

wait_for_mysql_socket(){
    info "Esperando respuesta de MySQL..."
    for _ in $(seq 1 90); do
        if mysqladmin ping --silent >/dev/null 2>&1; then
            msg "MySQL responde."
            return 0
        fi
        sleep 2
    done
    systemctl status mysql --no-pager || true
    journalctl -u mysql -n 80 --no-pager || true
    die "MySQL no respondió en 180 segundos."
}

sql_quote(){
    local value="$1"
    value="${value//\\/\\\\}"
    value="${value//\'/\\\'}"
    printf "'%s'" "$value"
}

write_mysql_client_file(){
    install -d -o root -g root -m 700 "$(dirname "$MYSQL_CNF")"
    MYSQL_PASS_FOR_FILE="$MYSQL_ROOT_PASSWORD" MYSQL_CNF_PATH="$MYSQL_CNF" python3 - <<'PY'
import os
p = os.environ["MYSQL_CNF_PATH"]
password = os.environ["MYSQL_PASS_FOR_FILE"]
password = password.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
password = password.replace("#", "\\#").replace(";", "\\;")
with open(p, "w", encoding="utf-8") as f:
    f.write("[client]\nuser=root\npassword=" + password + "\nhost=localhost\n")
os.chmod(p, 0o600)
PY
    chown root:root "$MYSQL_CNF"
}

configure_mysql_credentials(){
    local root_access=0 root_sql
    echo
    echo -e "${CYAN}CONFIGURACIÓN DE CREDENCIALES ROOT DE MYSQL${NC}"

    if mysql -u root -Nse "SELECT 1" >/dev/null 2>&1; then
        root_access=1
    else
        read -r -s -p "Contraseña ROOT actual de MySQL (si existe): " MYSQL_ROOT_OLD_PASSWORD; echo
        MYSQL_OLD_PASS="$MYSQL_ROOT_OLD_PASSWORD" python3 - <<'PY'
import os
p=os.environ["MYSQL_OLD_PASS"]
p=p.replace("\\","\\\\").replace("\n","\\n").replace("\r","\\r").replace("#","\\#").replace(";","\\;")
with open("/root/.invisap-old-mysql.cnf","w",encoding="utf-8") as f:
    f.write("[client]\nuser=root\npassword="+p+"\nhost=localhost\n")
os.chmod("/root/.invisap-old-mysql.cnf",0o600)
PY
        if mysql --defaults-extra-file=/root/.invisap-old-mysql.cnf -Nse "SELECT 1" >/dev/null 2>&1; then
            root_access=2
        else
            rm -f /root/.invisap-old-mysql.cnf
            die "No se pudo autenticar como root de MySQL. No se modificaron las bases de datos."
        fi
    fi

    while true; do
        read -r -s -p "Nueva contraseña ROOT de MySQL (mínimo 12 caracteres): " MYSQL_ROOT_PASSWORD; echo
        read -r -s -p "Repite la contraseña ROOT: " root_sql; echo
        if (( ${#MYSQL_ROOT_PASSWORD} < 12 )); then
            warn "Usa al menos 12 caracteres."
        elif [[ "$MYSQL_ROOT_PASSWORD" =~ [[:space:]] ]]; then
            warn "La contraseña root no debe contener espacios ni saltos de línea."
        elif [[ "$MYSQL_ROOT_PASSWORD" != "$root_sql" ]]; then
            warn "Las contraseñas no coinciden."
        else
            break
        fi
    done

    local qroot
    qroot="$(sql_quote "$MYSQL_ROOT_PASSWORD")"
    if (( root_access == 1 )); then
        mysql -u root -e "ALTER USER 'root'@'localhost' IDENTIFIED WITH caching_sha2_password BY ${qroot}; FLUSH PRIVILEGES;"
    else
        mysql --defaults-extra-file=/root/.invisap-old-mysql.cnf -e "ALTER USER 'root'@'localhost' IDENTIFIED WITH caching_sha2_password BY ${qroot}; FLUSH PRIVILEGES;"
        rm -f /root/.invisap-old-mysql.cnf
    fi
    write_mysql_client_file
    unset MYSQL_ROOT_OLD_PASSWORD root_sql

    msg "Credenciales root configuradas."
}

mysql_root(){
    mysql --defaults-extra-file="$MYSQL_CNF" "$@"
}

create_databases(){
    local quser qpass
    quser="$(sql_quote "$DB_USER")"
    qpass="$(sql_quote "$DB_PASSWORD")"
    info "Creando/verificando bases de datos y usuario de INVISAP..."
    mysql_root <<SQL
SET GLOBAL restrict_fk_on_non_standard_key = OFF;
CREATE DATABASE IF NOT EXISTS \`${DB_MAIN}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE IF NOT EXISTS \`${DB_SECURITY}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS ${quser}@'localhost' IDENTIFIED WITH caching_sha2_password BY ${qpass};
CREATE USER IF NOT EXISTS ${quser}@'127.0.0.1' IDENTIFIED WITH caching_sha2_password BY ${qpass};
ALTER USER ${quser}@'localhost' IDENTIFIED WITH caching_sha2_password BY ${qpass};
ALTER USER ${quser}@'127.0.0.1' IDENTIFIED WITH caching_sha2_password BY ${qpass};
GRANT ALL PRIVILEGES ON \`${DB_MAIN}\`.* TO ${quser}@'localhost';
GRANT ALL PRIVILEGES ON \`${DB_MAIN}\`.* TO ${quser}@'127.0.0.1';
GRANT ALL PRIVILEGES ON \`${DB_SECURITY}\`.* TO ${quser}@'localhost';
GRANT ALL PRIVILEGES ON \`${DB_SECURITY}\`.* TO ${quser}@'127.0.0.1';
FLUSH PRIVILEGES;
SQL
    msg "Bases de datos y usuario preparados."
}

database_has_tables(){
    local db="$1" count
    count="$(mysql_root -Nse "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='${db}';")"
    [[ "$count" =~ ^[0-9]+$ ]] && (( count > 0 ))
}

database_is_incomplete(){
    local db="$1" dump="$2" expected current
    expected="$(grep -ciE '^[[:space:]]*CREATE[[:space:]]+TABLE' "$dump" || true)"
    current="$(mysql_root -Nse "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='${db}';")"
    [[ "$current" =~ ^[0-9]+$ && "$expected" =~ ^[0-9]+$ ]] && (( current > 0 && current < expected ))
}

import_one_database(){
    local db="$1" dump="$2" original="$3" tmp_sql
    [[ -s "$dump" ]] || die "No existe el respaldo SQL requerido: ${dump}"

    # Si hubo un intento fallido previo que dejó la base a medias, la recrea limpia automáticamente.
    if database_is_incomplete "$db" "$dump"; then
        warn "Se detectó una importación incompleta previa en ${db}. Recreando base limpia..."
        mysql_root -e "DROP DATABASE IF EXISTS \`${db}\`; CREATE DATABASE \`${db}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
    elif database_has_tables "$db"; then
        warn "${db} ya contiene todas sus tablas; no se sobrescribirá para proteger los datos existentes."
        return 0
    fi

    tmp_sql="$(mktemp /tmp/invisap-import.XXXXXX.sql)"
    python3 - "$dump" "$original" "$db" > "$tmp_sql" <<'PY'
import pathlib, re, sys
source, old, new = sys.argv[1:]
text = pathlib.Path(source).read_text(encoding="utf-8-sig")
text = text.replace(f"`{old}`", f"`{new}`")

# El dump incluye una versión obsoleta de este trigger. Se instalará después
# de la importación mediante una migración compatible con el esquema actual.
text = re.sub(
    r"DELIMITER\s+\$\$\s*CREATE\s+TRIGGER\s+`trg_cambiar_estatus_solicitud`.*?END\s*\$\$\s*DELIMITER\s*;",
    "",
    text,
    flags=re.IGNORECASE | re.DOTALL
)

# 1) Eliminar DEFINER y cambiar SQL SECURITY DEFINER a INVOKER en vistas
#    para evitar errores de permisos al restaurar en otra máquina/usuario.
text = re.sub(r"DEFINER\s*=\s*`[^`]*`\s*@\s*`[^`]*`\s*", "", text, flags=re.IGNORECASE)
text = re.sub(r"SQL\s+SECURITY\s+DEFINER", "SQL SECURITY INVOKER", text, flags=re.IGNORECASE)

# 2) Detectar todas las columnas referenciadas en FOREIGN KEY (...) REFERENCES `tabla` (`columna`)
#    y asegurar que tengan un índice en la tabla referenciada antes de aplicar las restricciones en MySQL 9.x.
refs = set(re.findall(
    r"REFERENCES\s+`([^`]+)`\s*\(\s*`([^`]+)`\s*\)",
    text,
    flags=re.IGNORECASE
))

extra_indexes = []
for ref_table, ref_col in sorted(refs):
    idx_name = f"idx_auto_{ref_table}_{ref_col}"[:60]
    extra_indexes.append(
        f"ALTER TABLE `{ref_table}` ADD INDEX `{idx_name}` (`{ref_col}`);"
    )

if extra_indexes:
    idx_sql = "\n-- Índices de compatibilidad MySQL 9.x\n" + "\n".join(extra_indexes) + "\n\n"
    match = re.search(r"^ALTER TABLE\s+`[^`]+`\s+ADD\s+CONSTRAINT", text, flags=re.MULTILINE | re.IGNORECASE)
    if match:
        text = text[:match.start()] + idx_sql + text[match.start():]
    else:
        text = text + "\n" + idx_sql

sys.stdout.write("SET SESSION restrict_fk_on_non_standard_key=OFF;\n")
sys.stdout.write("SET FOREIGN_KEY_CHECKS=0;\n")
sys.stdout.write(text)
sys.stdout.write("\nSET FOREIGN_KEY_CHECKS=1;\n")
PY
    if ! mysql_root < "$tmp_sql"; then
        rm -f "$tmp_sql"
        die "Falló la importación de ${db}. Revisa el registro de MySQL."
    fi
    rm -f "$tmp_sql"
    msg "Base ${db} importada y saneada correctamente."
}

repair_inspection_trigger(){
    local matching_columns
    info "Verificando el esquema antes de actualizar el trigger de inspecciones..."
    matching_columns="$(mysql_root -Nse "
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema='${DB_MAIN}'
          AND (
              (table_name='inspeccion' AND column_name='obra_gestionar_proyectos_codigo_proyecto')
              OR (table_name='solicitudes' AND column_name IN ('id_solicitudes', 'estatus_solicitud'))
              OR (table_name='proyecto_has_solicitudes' AND column_name IN ('proyecto_codigo_proyecto', 'solicitudes_id_solicitudes'))
          );")"
    [[ "$matching_columns" == "5" ]] || die "El esquema ${DB_MAIN} no tiene las columnas esperadas; no se modificó el trigger."

    mysql_root <<SQL
USE \`${DB_MAIN}\`;
DROP TRIGGER IF EXISTS \`trg_cambiar_estatus_solicitud\`;
DELIMITER //
CREATE TRIGGER \`trg_cambiar_estatus_solicitud\`
AFTER INSERT ON \`inspeccion\`
FOR EACH ROW
BEGIN
    UPDATE \`solicitudes\` s
    INNER JOIN \`proyecto_has_solicitudes\` phs
        ON phs.\`solicitudes_id_solicitudes\` = s.\`id_solicitudes\`
    SET s.\`estatus_solicitud\` = 'En Proceso'
    WHERE phs.\`proyecto_codigo_proyecto\` = NEW.\`obra_gestionar_proyectos_codigo_proyecto\`
      AND s.\`estatus_solicitud\` = 'Pendiente';
END//
DELIMITER ;
SQL
    msg "Trigger de inspecciones instalado/actualizado sin reimportar los datos."
}

import_databases(){
    info "Verificando archivos SQL e importando bases de datos..."
    import_one_database "$DB_MAIN" "$APP_DIR/BD/invilara.sql" "invilara"
    import_one_database "$DB_SECURITY" "$APP_DIR/BD/invilara_seguridad.sql" "invilara_seguridad"
    repair_inspection_trigger
}

install_application(){
    info "Descargando/preparando INVISAP..."
    install -d -m 755 "$INSTALL_ROOT"
    if [[ -d "$APP_ROOT/.git" ]]; then
        if [[ -z "$(git -C "$APP_ROOT" status --porcelain)" ]]; then
            git -C "$APP_ROOT" pull --ff-only
        else
            warn "El repositorio tiene cambios locales; no se ejecutará git pull para no sobrescribirlos."
        fi
    else
        if [[ -e "$APP_ROOT" ]]; then
            local backup="${APP_ROOT}.backup.$(date +%Y%m%d_%H%M%S)"
            mv "$APP_ROOT" "$backup"
            warn "La carpeta anterior se conservó en ${backup}."
        fi
        git clone --depth 1 "$REPO_URL" "$APP_ROOT"
    fi
    [[ -f "$APP_DIR/app.py" ]] || die "No se encontró my-app/app.py en el repositorio."
    [[ -f "$APP_DIR/run.py" ]] || warn "No se encontró run.py; se usará la entrada WSGI app:application."
    [[ -d "$APP_DIR/BD" ]] || die "No se encontró la carpeta BD."
}

select_requirements(){
    if [[ -f "$APP_DIR/requirements-actualizado.txt" ]]; then
        REQUIREMENTS_FILE="$APP_DIR/requirements-actualizado.txt"
    elif [[ -f "$APP_DIR/requirements.txt" ]]; then
        REQUIREMENTS_FILE="$APP_DIR/requirements.txt"
    else
        die "No se encontró requirements-actualizado.txt ni requirements.txt."
    fi
    msg "Dependencias seleccionadas: $(basename "$REQUIREMENTS_FILE")"
}

install_python_environment(){
    local normalized
    info "Preparando el entorno virtual Python..."
    select_requirements

    if [[ -x "$VENV_DIR/bin/python" ]]; then
        if ! "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1; then
            local broken="${VENV_DIR}.incompleto.$(date +%Y%m%d_%H%M%S)"
            mv "$VENV_DIR" "$broken"
            warn "El entorno virtual incompleto se conservó en ${broken}."
        fi
    fi
    if [[ ! -x "$VENV_DIR/bin/python" ]]; then
        "$PYTHON_BIN" -m venv "$VENV_DIR"
    fi

    normalized="$(mktemp /tmp/invisap-requirements.XXXXXX.txt)"
    python3 - "$REQUIREMENTS_FILE" > "$normalized" <<'PY'
import pathlib, sys
raw = pathlib.Path(sys.argv[1]).read_bytes()
if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
    content = raw.decode("utf-16")
else:
    content = raw.decode("utf-8-sig")
sys.stdout.write(content.replace("\r\n", "\n").replace("\r", "\n"))
PY

    "$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel
    info "Instalando dependencias (se priorizan ruedas binarias para reducir compilaciones)..."
    export MAKEFLAGS="-j1"
    export CMAKE_BUILD_PARALLEL_LEVEL=1
    "$VENV_DIR/bin/python" -m pip install --prefer-binary --no-cache-dir -r "$normalized"
    rm -f "$normalized"
    "$VENV_DIR/bin/python" -m pip install --prefer-binary "gunicorn>=23,<24"

    "$VENV_DIR/bin/python" - <<'PY'
import flask, mysql.connector, dotenv
print("Flask:", flask.__version__ if hasattr(flask, "__version__") else "instalado")
print("MySQL Connector:", mysql.connector.__version__)
print("python-dotenv: instalado")
PY
    "$VENV_DIR/bin/gunicorn" --version >/dev/null
    msg "Entorno virtual y dependencias comprobados."
}

write_environment_files(){
    info "Creando configuración de entorno..."
    export INV_DB_HOST="127.0.0.1" INV_DB_USER="$DB_USER" INV_DB_PASSWORD="$DB_PASSWORD"
    export INV_DB_MAIN="$DB_MAIN" INV_DB_SECURITY="$DB_SECURITY"
    export INV_MAIL_USER="$MAIL_USERNAME" INV_MAIL_PASSWORD="$MAIL_PASSWORD"
    export INV_APP_PORT="$APP_PORT"
    python3 - "$APP_DIR/.env" <<'PY'
import os, sys
values = {
    "DB_HOST": os.environ["INV_DB_HOST"],
    "DB_USER": os.environ["INV_DB_USER"],
    "DB_PASSWORD": os.environ["INV_DB_PASSWORD"],
    "DB_NAME": os.environ["INV_DB_MAIN"],
    "DB_NAME_SEGURIDAD": os.environ["INV_DB_SECURITY"],
    "DB_AUTH_PLUGIN": "caching_sha2_password",
    "MAIL_USERNAME": os.environ["INV_MAIL_USER"],
    "MAIL_PASSWORD": os.environ["INV_MAIL_PASSWORD"],
    "SESSION_COOKIE_SECURE": "false",
}
for key, value in values.items():
    if "\n" in value or "\r" in value:
        raise SystemExit(f"Valor no válido para {key}: no se permiten saltos de línea")
with open(sys.argv[1], "w", encoding="utf-8") as f:
    for key, value in values.items():
        f.write(f"{key}={value}\n")
os.chmod(sys.argv[1], 0o640)
PY

    if [[ ! -f "$APP_DIR/claveApi.py" ]]; then
        local secret
        secret="$(openssl rand -hex 32)"
        printf 'SECRET_KEY = "%s"\n' "$secret" > "$APP_DIR/claveApi.py"
    fi
    chmod 640 "$APP_DIR/claveApi.py" "$APP_DIR/.env"
    msg "Archivo .env y clave de aplicación preparados."
}

create_gunicorn_configuration(){
    cat > "$GUNICORN_CONF" <<EOF
# Configuración generada por el instalador INVISAP.
import os
from dotenv import load_dotenv

chdir = ${APP_DIR@Q}
load_dotenv(os.path.join(chdir, ".env"), override=True)
bind = "127.0.0.1:${APP_PORT}"
workers = 1
worker_class = "gthread"
threads = 4
timeout = 120
graceful_timeout = 30
keepalive = 5
accesslog = ${ACCESS_LOG@Q}
errorlog = ${LOG_FILE@Q}
capture_output = True
loglevel = "info"
pidfile = ${MYSQL_PID_FILE@Q}

def post_worker_init(worker):
    try:
        from services.ia_prioridad_service import iniciar_scheduler
        iniciar_scheduler()
        worker.log.info("Scheduler de prioridad iniciado.")
    except Exception:
        worker.log.exception("No se pudo iniciar el scheduler de prioridad.")
EOF
    chmod 640 "$GUNICORN_CONF"
}

configure_permissions(){
    ADMIN_USER="${SUDO_USER:-root}"
    id "$ADMIN_USER" >/dev/null 2>&1 || ADMIN_USER="root"
    getent group "$APP_GROUP" >/dev/null 2>&1 || die "No existe el grupo ${APP_GROUP}."

    info "Configurando permisos para edición directa (${ADMIN_USER}) y servidor (${APP_GROUP})..."

    # Habilita acceso y lectura en el directorio base elegido (ej. /var/www o Documentos)
    chown "${ADMIN_USER}:${APP_GROUP}" "$INSTALL_ROOT"
    chmod 775 "$INSTALL_ROOT"

    # Si el usuario instaló dentro de su carpeta /home/<usuario>, aseguramos permiso de paso
    # (+x) en cada directorio padre para que www-data pueda llegar hasta APP_DIR.
    local current_path="$INSTALL_ROOT"
    while [[ "$current_path" != "/" && -n "$current_path" ]]; do
        chmod o+x "$current_path" 2>/dev/null || true
        current_path="$(dirname "$current_path")"
    done

    # Asigna el usuario actual como propietario de todo el proyecto y www-data como grupo.
    # Usa setgid (2775 en carpetas) y permisos 664/775 para permitir edición libre en VS Code
    # o el editor de texto del sistema sin perder acceso de lectura/ejecución para Gunicorn.
    chown -R "${ADMIN_USER}:${APP_GROUP}" "$APP_ROOT"
    find "$APP_ROOT" -type d -exec chmod 2775 {} +
    find "$APP_ROOT" -type f -exec chmod 664 {} +

    # Permisos de ejecución para los binarios del entorno virtual Python.
    if [[ -d "$VENV_DIR/bin" ]]; then
        find "$VENV_DIR/bin" -type f -exec chmod 775 {} +
    fi

    # Protege archivos sensibles con credenciales (legibles/editables solo por el usuario y www-data).
    chmod 660 "$APP_DIR/.env" "$APP_DIR/claveApi.py" "$GUNICORN_CONF"

    # Directorio de instancia y registros: escritura compartida entre el usuario y www-data.
    install -d -o "$ADMIN_USER" -g "$APP_GROUP" -m 2775 "$APP_DIR/instance"
    touch "$LOG_FILE" "$ACCESS_LOG"
    chown "${ADMIN_USER}:${APP_GROUP}" "$LOG_FILE" "$ACCESS_LOG"
    chmod 664 "$LOG_FILE" "$ACCESS_LOG"

    # Directorio de ejecución PID de Gunicorn.
    install -d -o www-data -g www-data -m 750 "$MYSQL_PID_DIR"

    # Si VS Code está instalado como Flatpak en el sistema, le concede permiso automático
    # para navegar y guardar archivos dentro de la ruta elegida.
    if command -v flatpak >/dev/null 2>&1 && [[ "$ADMIN_USER" != "root" ]]; then
        su - "$ADMIN_USER" -c "flatpak override --user --filesystem='${INSTALL_ROOT}' com.visualstudio.code" >/dev/null 2>&1 || true
        su - "$ADMIN_USER" -c "flatpak override --user --filesystem='${INSTALL_ROOT}' com.visualstudio.code-oss" >/dev/null 2>&1 || true
    fi

    msg "Permisos configurados: ${ADMIN_USER} puede editar libremente en ${INSTALL_ROOT} y ${APP_ROOT}."
}

test_mysql_application_user(){
    info "Probando conexión con el usuario de la aplicación..."
    DB_TEST_USER="$DB_USER" DB_TEST_PASSWORD="$DB_PASSWORD" DB_TEST_MAIN="$DB_MAIN" \
    "$VENV_DIR/bin/python" - <<'PY'
import os, mysql.connector
cnx = mysql.connector.connect(
    host="127.0.0.1", port=3306,
    user=os.environ["DB_TEST_USER"],
    password=os.environ["DB_TEST_PASSWORD"],
    database=os.environ["DB_TEST_MAIN"],
    connection_timeout=10
)
cur = cnx.cursor()
cur.execute("SELECT VERSION()")
print("Conexión correcta. MySQL:", cur.fetchone()[0])
cur.close()
cnx.close()
PY
}

test_python_import(){
    info "Comprobando importación WSGI de Flask..."
    cd "$APP_DIR"
    "$VENV_DIR/bin/python" - <<'PY'
from dotenv import load_dotenv
load_dotenv(".env", override=True)
import app
assert hasattr(app, "application"), "app.py no expone el objeto WSGI application"
assert hasattr(app, "app"), "app.py no expone el objeto Flask app"
print("Importación correcta: app:application")
PY
    msg "Aplicación Flask importada correctamente."
}

install_control_scripts(){
    info "Instalando comandos de control manual..."
    create_gunicorn_configuration
    chown "${ADMIN_USER}:${APP_GROUP}" "$GUNICORN_CONF"
    chmod 660 "$GUNICORN_CONF"

    cat > "$START_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR=${APP_DIR@Q}
VENV_DIR=${VENV_DIR@Q}
MYSQL_CNF=${MYSQL_CNF@Q}
PID_DIR=${MYSQL_PID_DIR@Q}
PID_FILE=${MYSQL_PID_FILE@Q}
LOG_FILE=${LOG_FILE@Q}
PORT=${APP_PORT@Q}

if [[ "\$EUID" -ne 0 ]]; then exec sudo "\$0" "\$@"; fi
if [[ -f "\$PID_FILE" ]]; then
    old_pid="\$(cat "\$PID_FILE" 2>/dev/null || true)"
    if [[ "\$old_pid" =~ ^[0-9]+$ ]] && kill -0 "\$old_pid" 2>/dev/null &&
       ps -p "\$old_pid" -o args= 2>/dev/null | grep -q '[g]unicorn'; then
        echo "[INFO] INVISAP ya está iniciado (PID \$old_pid)."
        exit 0
    fi
    rm -f "\$PID_FILE"
fi

echo "[INFO] Iniciando MySQL..."
systemctl start mysql
echo "[INFO] Esperando a MySQL..."
ready=0
for _ in {1..90}; do
    if mysqladmin --defaults-extra-file="\$MYSQL_CNF" ping --silent >/dev/null 2>&1; then ready=1; break; fi
    sleep 2
done
if [[ "\$ready" -ne 1 ]]; then
    echo "[ERROR] MySQL no respondió. Revisa: journalctl -u mysql -n 100"
    exit 1
fi

if [[ ! -x "\$VENV_DIR/bin/gunicorn" || ! -f "\$APP_DIR/invisap_gunicorn_conf.py" ]]; then
    echo "[ERROR] Faltan Gunicorn o su configuración. Ejecuta nuevamente el instalador."
    exit 1
fi

install -d -o www-data -g www-data -m 750 "\$PID_DIR"
echo "[INFO] Iniciando Flask/Gunicorn..."
cd "\$APP_DIR"
runuser -u www-data -- "\$VENV_DIR/bin/gunicorn" --daemon --config "\$APP_DIR/invisap_gunicorn_conf.py" app:application

for _ in {1..20}; do
    if [[ -s "\$PID_FILE" ]]; then
        pid="\$(cat "\$PID_FILE")"
        if [[ "\$pid" =~ ^[0-9]+$ ]] && kill -0 "\$pid" 2>/dev/null; then
            code="\$(curl -sS --max-time 3 -o /dev/null -w '%{http_code}' "http://127.0.0.1:\${PORT}/" 2>/dev/null || true)"
            if [[ "\$code" =~ ^[23][0-9][0-9]$ ]]; then
                echo "[OK] INVISAP está ejecutándose."
                echo "[OK] URL: http://127.0.0.1:\${PORT}/"
                echo "[OK] PID: \$pid"
                echo "[OK] Registro: \$LOG_FILE"
                exit 0
            fi
        fi
    fi
    sleep 1
done

echo "[ERROR] Gunicorn no pudo iniciar o la aplicación no respondió."
tail -n 80 "\$LOG_FILE" 2>/dev/null || true
exit 1
EOF

    cat > "$STOP_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
PID_FILE=${MYSQL_PID_FILE@Q}
if [[ "\$EUID" -ne 0 ]]; then exec sudo "\$0" "\$@"; fi

if [[ -s "\$PID_FILE" ]]; then
    pid="\$(cat "\$PID_FILE" 2>/dev/null || true)"
    if [[ "\$pid" =~ ^[0-9]+$ ]] && kill -0 "\$pid" 2>/dev/null &&
       ps -p "\$pid" -o args= 2>/dev/null | grep -q '[g]unicorn'; then
        echo "[INFO] Deteniendo INVISAP (PID \$pid)..."
        kill -TERM "\$pid"
        for _ in {1..30}; do
            kill -0 "\$pid" 2>/dev/null || break
            sleep 1
        done
        if kill -0 "\$pid" 2>/dev/null; then
            echo "[AVISO] Gunicorn no respondió a SIGTERM; enviando SIGKILL."
            kill -KILL "\$pid" 2>/dev/null || true
        fi
    fi
    rm -f "\$PID_FILE"
else
    echo "[INFO] No hay PID de INVISAP registrado."
fi

if systemctl is-active --quiet mysql; then
    echo "[INFO] Deteniendo MySQL..."
    systemctl stop mysql
fi
echo "[OK] INVISAP y MySQL están detenidos."
EOF

    cat > "$STATUS_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
PID_FILE=${MYSQL_PID_FILE@Q}
PORT=${APP_PORT@Q}
if [[ "\$EUID" -ne 0 ]]; then exec sudo "\$0" "\$@"; fi

if [[ -s "\$PID_FILE" ]]; then
    pid="\$(cat "\$PID_FILE" 2>/dev/null || true)"
    if [[ "\$pid" =~ ^[0-9]+$ ]] && kill -0 "\$pid" 2>/dev/null &&
       ps -p "\$pid" -o args= 2>/dev/null | grep -q '[g]unicorn'; then
        echo "[OK] INVISAP activo (PID \$pid)."
        curl -sS --max-time 3 -o /dev/null -w "[INFO] HTTP: %{http_code}\\n" "http://127.0.0.1:\${PORT}/" || true
    else
        echo "[INFO] INVISAP detenido (PID obsoleto)."
    fi
else
    echo "[INFO] INVISAP detenido."
fi
if systemctl is-active --quiet mysql; then echo "[OK] MySQL activo."; else echo "[INFO] MySQL detenido."; fi
echo "[INFO] URL local: http://127.0.0.1:\${PORT}/"
EOF

    cat > "$LOGS_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
LOG_FILE=${LOG_FILE@Q}
ACCESS_LOG=${ACCESS_LOG@Q}
if [[ "\$EUID" -ne 0 ]]; then exec sudo "\$0" "\$@"; fi
echo "===== ERRORES / APLICACIÓN ====="
tail -n 100 -f "\$LOG_FILE" "\$ACCESS_LOG"
EOF

    cat > "$PANEL_SCRIPT" <<EOF
#!/usr/bin/env bash
set -Eeuo pipefail
if [[ "\$EUID" -ne 0 ]]; then exec sudo "\$0" "\$@"; fi
while true; do
    clear 2>/dev/null || true
    echo "================================================"
    echo "             PANEL DE CONTROL INVISAP"
    echo "================================================"
    echo "1) Iniciar INVISAP y MySQL"
    echo "2) Detener INVISAP y MySQL"
    echo "3) Reiniciar INVISAP y MySQL"
    echo "4) Consultar estado"
    echo "5) Ver registros"
    echo "0) Salir"
    echo
    read -r -p "Selecciona una opción: " option
    case "\$option" in
        1) "${START_SCRIPT}"; read -r -p "Presiona ENTER para continuar..." ;;
        2) "${STOP_SCRIPT}"; read -r -p "Presiona ENTER para continuar..." ;;
        3) "${STOP_SCRIPT}"; "${START_SCRIPT}"; read -r -p "Presiona ENTER para continuar..." ;;
        4) "${STATUS_SCRIPT}"; read -r -p "Presiona ENTER para continuar..." ;;
        5) "${LOGS_SCRIPT}" ;;
        0) exit 0 ;;
        *) echo "Opción no válida."; sleep 1 ;;
    esac
done
EOF

    chmod 755 "$START_SCRIPT" "$STOP_SCRIPT" "$STATUS_SCRIPT" "$LOGS_SCRIPT" "$PANEL_SCRIPT"
    chown root:root "$START_SCRIPT" "$STOP_SCRIPT" "$STATUS_SCRIPT" "$LOGS_SCRIPT" "$PANEL_SCRIPT"
    msg "Panel y comandos instalados."
}

test_http(){
    info "Realizando prueba real de inicio y respuesta HTTP..."
    "$START_SCRIPT"
    local code
    code="$(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://127.0.0.1:${APP_PORT}/" 2>/dev/null || true)"
    [[ "$code" =~ ^[23][0-9][0-9]$ ]] || {
        tail -n 100 "$LOG_FILE" 2>/dev/null || true
        "$STOP_SCRIPT" || true
        die "La prueba HTTP falló (código ${code:-sin respuesta})."
    }
    msg "INVISAP respondió por HTTP (${code})."
    "$STOP_SCRIPT"
}

validate_final_state(){
    info "Verificando que no queden servicios automáticos..."
    systemctl disable mysql >/dev/null 2>&1 || true
    if systemctl is-enabled --quiet mysql; then die "MySQL quedó habilitado para el arranque automático."; fi
    [[ -x "$START_SCRIPT" && -x "$STOP_SCRIPT" && -x "$STATUS_SCRIPT" && -x "$PANEL_SCRIPT" ]] || die "Faltan comandos de control."
    [[ -x "$VENV_DIR/bin/python" && -x "$VENV_DIR/bin/gunicorn" ]] || die "El entorno virtual está incompleto."
    [[ -s "$MYSQL_CNF" ]] || die "Falta el archivo protegido de credenciales MySQL."
    [[ -f "$MYSQL_SERVER_CONF" ]] || die "Falta la configuración persistente de MySQL."
    if systemctl is-active --quiet mysql; then systemctl stop mysql; fi
    msg "Validación correcta. INVISAP y MySQL quedaron detenidos."
}

show_final_information(){
    echo
    echo -e "${GREEN}============================================================${NC}"
    echo "             INSTALACIÓN COMPLETADA"
    echo -e "${GREEN}============================================================${NC}"
    echo
    echo "INVISAP está instalado y quedó DETENIDO."
    echo
    echo "Panel de control:"
    echo "  sudo ${PANEL_SCRIPT}"
    echo
    echo "Comandos directos:"
    echo "  sudo ${START_SCRIPT}"
    echo "  sudo ${STOP_SCRIPT}"
    echo "  sudo ${STATUS_SCRIPT}"
    echo "  sudo ${LOGS_SCRIPT}"
    echo
    echo "URL local: http://127.0.0.1:${APP_PORT}/"
    echo "Directorio: ${APP_ROOT} (editable por ${ADMIN_USER})"
    echo "Entorno:    ${VENV_DIR}"
    echo
    echo "MySQL ${MYSQL_VERSION}: no arranca automáticamente."
    echo "INVISAP: no tiene servicio systemd ni arranque automático."
    echo "La aplicación y MySQL escuchan únicamente en localhost."
}

main(){
    require_root
    check_platform
    ask_configuration
    echo
    read -r -p "Presiona ENTER para comenzar la instalación..."
    install_os_packages
    install_mysql
    create_databases
    install_application
    install_python_environment
    import_databases
    write_environment_files
    create_gunicorn_configuration
    configure_permissions
    test_mysql_application_user
    test_python_import
    install_control_scripts
    test_http
    validate_final_state
    show_final_information
}

main "$@"
