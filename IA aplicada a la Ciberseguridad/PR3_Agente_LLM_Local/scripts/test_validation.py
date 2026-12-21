import json

from src.validation import validate_overrides

# Casos de prueba: uno válido y varios que deben ser rechazados
casos = {
    "válido (el propuesto por el LLM)": {"host": "127.0.0.1", "port": 3000, "host_timeout": "90s", "max_retries": 1, "use_sV": True},
    "host distinto": {"host": "192.168.1.10", "port": 3000},
    "puerto distinto": {"port": 80},
    "timeout demasiado alto": {"host_timeout": "300s"},
    "timeout con formato raro": {"host_timeout": "2 minutos"},
    "reintentos de más": {"max_retries": 5},
    "clave no permitida": {"host_timeout": "100s", "extra_flags": "-A"},
    "no es un objeto": ["127.0.0.1"],
}

for nombre, overrides in casos.items():
    final, aceptado, errores = validate_overrides(overrides)
    print(f"{nombre}: {'ACEPTADO' if aceptado else 'RECHAZADO'}")
    if errores:
        print("  motivos:", " | ".join(errores))
    print("  config final:", json.dumps(final))
