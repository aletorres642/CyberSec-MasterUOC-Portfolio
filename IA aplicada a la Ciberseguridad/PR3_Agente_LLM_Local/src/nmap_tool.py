"""Tool de Nmap para el Agente 1 (Scanner).
No llama al LLM. Solo construye y ejecuta el comando Nmap con parámetros controlados."""
import json
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.tools import tool

# Configuración base segura (B.1 del enunciado). Son los valores por defecto de la tool.
BASE_CONFIG = {
    "host": "127.0.0.1",
    "port": 3000,
    "use_sV": True,
    "host_timeout": "120s",
    "max_retries": 1,
    "output_path": "artifacts/nmap.xml",
}

# Objetivo permitido. La tool los exige siempre, vengan los parámetros de donde vengan
ALLOWED_HOST = "127.0.0.1"
ALLOWED_PORT = 3000

RUN_INFO_PATH = "artifacts/nmap_run_info.json"
COMMANDS_LOG = "logs/commands.log"


def _ahora():
    """Marca de tiempo UTC en formato ISO, por ejemplo 2026-12-19T13:55:00+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _nmap_version():
    """Primera línea de la salida de 'nmap -V' (por ejemplo 'Nmap version 7.991 ( https://nmap.org )')."""
    r = subprocess.run(["nmap", "-V"], capture_output=True, text=True)
    return r.stdout.splitlines()[0]


def _log_comando(linea):
    """Añade una línea al registro de comandos (logs/commands.log)."""
    Path(COMMANDS_LOG).parent.mkdir(parents=True, exist_ok=True)
    with open(COMMANDS_LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def build_command(host, port, use_sV, host_timeout, max_retries, output_path):
    """Construye el comando como lista de argumentos (sin shell)."""
    cmd = ["nmap"]
    if use_sV:
        cmd.append("-sV")  # detección de servicio y versión
    cmd += [
        "-p", str(port),
        "--host-timeout", host_timeout,
        "--max-retries", str(max_retries),
        "-oX", output_path,  # salida en XML
        host,
    ]
    return cmd


@tool
def nmap_scan(
    host: str = BASE_CONFIG["host"],
    port: int = BASE_CONFIG["port"],
    use_sV: bool = BASE_CONFIG["use_sV"],
    host_timeout: str = BASE_CONFIG["host_timeout"],
    max_retries: int = BASE_CONFIG["max_retries"],
    output_path: str = BASE_CONFIG["output_path"],
) -> dict:
    """Ejecuta un escaneo Nmap controlado contra Juice Shop en 127.0.0.1:3000.
    Guarda el resultado en XML y devuelve el comando ejecutado, el código de retorno y los tiempos."""
    # Validación interna: el objetivo está fijado y no se puede cambiar
    if host != ALLOWED_HOST or port != ALLOWED_PORT:
        raise ValueError(f"Objetivo no permitido: {host}:{port}")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cmd = build_command(host, port, use_sV, host_timeout, max_retries, output_path)
    cmd_str = shlex.join(cmd)

    inicio = _ahora()
    t0 = time.monotonic()
    # timeout=150 es una red de seguridad por si Nmap se quedara colgado
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
    duracion = round(time.monotonic() - t0, 2)
    fin = _ahora()

    info = {
        "command": cmd_str,
        "nmap_version": _nmap_version(),
        "return_code": r.returncode,
        "started_at": inicio,
        "finished_at": fin,
        "duration_seconds": duracion,
        "output_path": output_path,
        "stderr": r.stderr.strip(),
    }
    # Guardamos el registro de la ejecución y la línea en commands.log
    Path(RUN_INFO_PATH).write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    _log_comando(f"{inicio} | rc={r.returncode} | {cmd_str}")
    return info
