"""Interacción con el LLM local (B.2): pide ajustes sobre la configuración base de Nmap.
El LLM nunca ejecuta nada. Solo devuelve un JSON con overrides."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from langchain_ollama import ChatOllama

from src.nmap_tool import BASE_CONFIG

# Datos de conexión al Ollama local, tomados de variables de entorno
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
TEMPERATURE = 0  # baja, para que la respuesta sea determinista
LLM_LOG_PATH = "artifacts/agent1_llm_log.json"

# Prompt corto y controlado: qué puede cambiar, los límites y el formato de salida
SYSTEM_PROMPT = (
    "You are configuring a safe Nmap scan for a local security lab. "
    "Respond ONLY with the JSON object. No explanations."
)
USER_PROMPT = f"""Base configuration:
- host: {BASE_CONFIG["host"]}
- port: {BASE_CONFIG["port"]}
- use_sV: {str(BASE_CONFIG["use_sV"]).lower()}
- host_timeout: {BASE_CONFIG["host_timeout"]}
- max_retries: {BASE_CONFIG["max_retries"]}

Constraints:
- Host must always be 127.0.0.1
- Port must always be 3000
- host_timeout must be <= 120s
- max_retries must be <= 1

Propose optional adjustments (for example, reducing timeout) as a JSON object with keys:
{{"host": "...", "port": 3000, "host_timeout": "100s", "max_retries": 1, "use_sV": true}}
Respond ONLY with the JSON object. No explanations."""


def _extraer_json(texto):
    """Convierte la respuesta del modelo en un diccionario. Devuelve None si no es JSON válido."""
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        # Por si el modelo añade texto alrededor, probamos con lo que hay entre la primera { y la última }
        m = re.search(r"\{.*\}", texto, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                return None
        return None


def _guardar_log(entrada):
    """Añade la interacción a artifacts/agent1_llm_log.json (una lista de interacciones)."""
    ruta = Path(LLM_LOG_PATH)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    historial = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    historial.append(entrada)
    ruta.write_text(json.dumps(historial, indent=2, ensure_ascii=False), encoding="utf-8")


def propose_overrides():
    """Consulta al LLM, registra la interacción y devuelve los overrides propuestos (o None)."""
    llm = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=TEMPERATURE,
        format="json",  # pide a Ollama que la salida sea JSON
    )
    respuesta = llm.invoke([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
    texto = respuesta.content
    overrides = _extraer_json(texto)

    _guardar_log({
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": OLLAMA_MODEL,
        "temperature": TEMPERATURE,
        "prompt": {"system": SYSTEM_PROMPT, "user": USER_PROMPT},
        "response_raw": texto,
        "overrides": overrides,
    })
    return overrides
