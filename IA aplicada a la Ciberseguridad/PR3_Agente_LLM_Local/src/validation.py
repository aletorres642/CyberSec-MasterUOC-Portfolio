"""Validación de los ajustes propuestos por el LLM (B.3)."""
import re

from src.nmap_tool import BASE_CONFIG

# Lista blanca: solo estas claves se aceptan
ALLOWED_KEYS = {"host", "port", "host_timeout", "max_retries", "use_sV"}
MAX_TIMEOUT_S = 120
MAX_RETRIES = 1


def validate_overrides(overrides):
    """Comprueba los overrides y devuelve (config_final, aceptados, errores).
    Si hay algún error se rechazan todos los cambios y se usa la configuración base."""
    # Si no es un diccionario (por ejemplo una lista o None) no hay nada que validar
    if not isinstance(overrides, dict):
        return dict(BASE_CONFIG), False, ["la respuesta no es un objeto JSON"]

    errores = []

    # Claves fuera de la lista blanca
    extra = set(overrides) - ALLOWED_KEYS
    if extra:
        errores.append(f"claves no permitidas: {sorted(extra)}")

    # El host tiene que ser exactamente 127.0.0.1
    if "host" in overrides and overrides["host"] != "127.0.0.1":
        errores.append(f"host no permitido: {overrides['host']}")

    # El puerto tiene que ser exactamente 3000 (type(...) is int descarta true/false)
    if "port" in overrides and not (type(overrides["port"]) is int and overrides["port"] == 3000):
        errores.append(f"puerto no permitido: {overrides['port']}")

    # host_timeout: formato '<número>s' y valor entre 1 y 120
    if "host_timeout" in overrides:
        valor = overrides["host_timeout"]
        m = re.fullmatch(r"(\d+)s", valor) if isinstance(valor, str) else None
        if not m:
            errores.append(f"host_timeout con formato no válido: {valor}")
        elif not 1 <= int(m.group(1)) <= MAX_TIMEOUT_S:
            errores.append(f"host_timeout fuera de rango (1-{MAX_TIMEOUT_S}s): {valor}")

    # max_retries: entero entre 0 y 1
    if "max_retries" in overrides:
        valor = overrides["max_retries"]
        if not (type(valor) is int and 0 <= valor <= MAX_RETRIES):
            errores.append(f"max_retries fuera de rango (0-{MAX_RETRIES}): {valor}")

    # use_sV: true o false
    if "use_sV" in overrides and not isinstance(overrides["use_sV"], bool):
        errores.append(f"use_sV debe ser true o false: {overrides['use_sV']}")

    if errores:
        return dict(BASE_CONFIG), False, errores

    # Todo correcto: fusionamos la configuración base con los overrides válidos
    return {**BASE_CONFIG, **overrides}, True, []
