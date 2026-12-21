"""Agente 1 (Scanner): config base -> el LLM propone ajustes -> validación -> la tool ejecuta Nmap -> normalización."""
import json
from datetime import datetime, timezone

from langchain_core.runnables import RunnableLambda

from src.llm_proposal import OLLAMA_MODEL, TEMPERATURE, propose_overrides
from src.nmap_tool import BASE_CONFIG, nmap_scan
from src.normalizer import FINDINGS_PATH, HASHES_PATH, normalizar
from src.validation import validate_overrides


def _log(mensaje):
    """Imprime un mensaje con la hora UTC, para que quede claro el orden de ejecución."""
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')} UTC] {mensaje}", flush=True)


def paso_proponer(estado):
    # El LLM propone ajustes sobre la configuración base (nunca ejecuta nada)
    _log(f"[1/4] Consultando al LLM local ({OLLAMA_MODEL}, temperatura {TEMPERATURE}) para proponer ajustes")
    estado["overrides"] = propose_overrides()
    _log(f"      Ajustes propuestos: {json.dumps(estado['overrides'])}")
    return estado


def paso_validar(estado):
    # Validamos los ajustes. Si algo falla, config_final es la configuración base
    _log("[2/4] Validando los ajustes propuestos")
    config, aceptados, errores = validate_overrides(estado["overrides"])
    estado["config_final"] = config
    estado["overrides_aceptados"] = aceptados
    estado["errores_validacion"] = errores
    if aceptados:
        _log("      Ajustes aceptados")
    else:
        _log(f"      Ajustes rechazados ({' | '.join(errores)}), se usa la configuración base")
    _log(f"      Configuración final: {json.dumps(config)}")
    return estado


def paso_escanear(estado):
    # La tool recibe solo los parámetros finales ya validados
    _log("[3/4] Ejecutando Nmap con la tool")
    estado["resultado_nmap"] = nmap_scan.invoke(estado["config_final"])
    _log(f"      Comando: {estado['resultado_nmap']['command']}")
    _log(f"      Return code: {estado['resultado_nmap']['return_code']}")
    return estado


def paso_normalizar(estado):
    # Convierte nmap.xml en findings.json y calcula los hashes
    _log("[4/4] Normalizando nmap.xml a findings.json")
    estado["findings"] = normalizar(estado)
    _log(f"      Generados {FINDINGS_PATH} y {HASHES_PATH}")
    return estado


# El agente es una cadena de cuatro pasos de LangChain (el operador | encadena un paso con el siguiente)
agente1 = (
    RunnableLambda(paso_proponer)
    | RunnableLambda(paso_validar)
    | RunnableLambda(paso_escanear)
    | RunnableLambda(paso_normalizar)
)

if __name__ == "__main__":
    _log(f"Agente 1 (Scanner) iniciado. Configuración base: {json.dumps(BASE_CONFIG)}")
    agente1.invoke({"base_config": dict(BASE_CONFIG)})
    _log("Agente 1 terminado")
