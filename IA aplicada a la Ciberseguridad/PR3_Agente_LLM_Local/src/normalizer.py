"""Normalización del XML de Nmap al JSON estándar findings.json (B.4)."""
import hashlib
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version as pkg_version
from pathlib import Path

import jsonschema
import xmltodict

from src.llm_proposal import LLM_LOG_PATH, OLLAMA_MODEL, TEMPERATURE
from src.nmap_tool import RUN_INFO_PATH

FINDINGS_PATH = "artifacts/findings.json"
HASHES_PATH = "artifacts/SHA256SUMS.txt"

# Contrato mínimo: los campos básicos que no se pueden eliminar
FINDINGS_SCHEMA = {
    "type": "object",
    "required": ["target", "services", "issues", "artifacts", "meta"],
    "properties": {
        "target": {
            "type": "object",
            "required": ["host", "url"],
            "properties": {"host": {"type": "string"}, "url": {"type": "string"}},
        },
        "services": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "port", "product", "version", "evidence"],
                "properties": {
                    "name": {"type": "string"},
                    "port": {"type": "integer"},
                    "product": {"type": "string"},
                    "version": {"type": "string"},
                    "evidence": {"type": "string"},
                },
            },
        },
        "issues": {"type": "array"},
        "artifacts": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["path", "type", "hash"],
                "properties": {
                    "path": {"type": "string"},
                    "type": {"type": "string"},
                    "hash": {
                        "type": "object",
                        "required": ["sha256"],
                        "properties": {"sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}},
                    },
                },
            },
        },
        "meta": {
            "type": "object",
            "required": ["generated_at", "nmap_version", "nmap_cmd"],
        },
    },
}


def sha256_file(ruta):
    """Calcula el SHA256 de un fichero leyéndolo por bloques."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def _iso_desde_epoch(segundos):
    """Convierte los segundos de Unix que da Nmap a fecha ISO en UTC."""
    return datetime.fromtimestamp(int(segundos), tz=timezone.utc).isoformat(timespec="seconds")


def parse_nmap_xml(ruta):
    """Lee el XML de Nmap y extrae host, servicios, sistema operativo y tiempos."""
    with open(ruta, "rb") as f:
        # force_list hace que estos elementos sean siempre listas, aunque solo haya uno
        doc = xmltodict.parse(f, force_list=("host", "port", "address", "hostname", "osmatch"))
    run = doc["nmaprun"]
    host = run["host"][0]

    direccion = next(a["@addr"] for a in host["address"] if a["@addrtype"] == "ipv4")
    hostnames = (host.get("hostnames") or {}).get("hostname", [])

    servicios = []
    for p in host["ports"]["port"]:
        svc = p.get("service") or {}
        servicios.append({
            "name": svc.get("@name", "unknown"),
            "port": int(p["@portid"]),
            "protocol": p["@protocol"],
            "state": p["state"]["@state"],
            "product": svc.get("@product", "unknown"),
            "version": svc.get("@version", "unknown"),
            "evidence": "nmap-service-info",
            "detection_method": svc.get("@method", "unknown"),
            "confidence": int(svc.get("@conf", 0)),
            "fingerprint_available": "@servicefp" in svc,
        })

    # El sistema operativo solo aparece si Nmap lo detecta (con -O). Si no, 'unknown'
    coincidencias = (host.get("os") or {}).get("osmatch", [])
    so = coincidencias[0]["@name"] if coincidencias else "unknown"

    fin = run["runstats"]["finished"]
    return {
        "address": direccion,
        "hostname": hostnames[0]["@name"] if hostnames else None,
        "services": servicios,
        "os": so,
        "nmap_version": run["@version"],
        "nmap_xml_args": run["@args"],
        "scan_started_at": _iso_desde_epoch(run["@start"]),
        "scan_finished_at": _iso_desde_epoch(fin["@time"]),
        "elapsed_seconds": float(fin["@elapsed"]),
        "exit": fin["@exit"],
    }


def detectar_issues(servicios):
    """Genera avisos informativos a partir de lo que Nmap dice. No inventa vulnerabilidades."""
    issues = []
    for s in servicios:
        if s["state"] == "open" and (s["product"] == "unknown" or s["detection_method"] == "table"):
            issues.append({
                "id": "service-not-fully-identified",
                "severity": "info",
                "port": s["port"],
                "title": "Servicio no identificado del todo por Nmap",
                "description": (
                    f"Nmap informa del servicio '{s['name']}' en el puerto {s['port']} con método "
                    f"'{s['detection_method']}' y confianza {s['confidence']}, y no ha obtenido producto ni versión."
                ),
                "evidence": "nmap-service-info",
            })
    return issues


def normalizar(estado):
    """Convierte artifacts/nmap.xml en artifacts/findings.json y calcula los hashes."""
    run_info = estado["resultado_nmap"]
    config = estado["config_final"]
    nmap = parse_nmap_xml(run_info["output_path"])

    # Artefactos con su SHA256 (findings.json no puede incluir su propio hash)
    artefactos = []
    for ruta, tipo in [
        (run_info["output_path"], "nmap-xml"),
        (RUN_INFO_PATH, "nmap-run-info"),
        (LLM_LOG_PATH, "llm-log"),
    ]:
        artefactos.append({"path": ruta, "type": tipo, "hash": {"sha256": sha256_file(ruta)}})

    findings = {
        "target": {
            "host": nmap["address"],
            # El esquema http viene de la definición del laboratorio (Juice Shop), no del nombre que da Nmap
            "url": f"http://{config['host']}:{config['port']}",
            "hostname": nmap["hostname"],
        },
        "services": nmap["services"],
        "issues": detectar_issues(nmap["services"]),
        "artifacts": artefactos,
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "nmap_version": nmap["nmap_version"],
            "nmap_cmd": run_info["command"],
            "nmap_xml_args": nmap["nmap_xml_args"],
            "os": nmap["os"],
            "scan": {
                "started_at": nmap["scan_started_at"],
                "finished_at": nmap["scan_finished_at"],
                "elapsed_seconds": nmap["elapsed_seconds"],
                "exit": nmap["exit"],
            },
            "execution": {
                "started_at": run_info["started_at"],
                "finished_at": run_info["finished_at"],
                "duration_seconds": run_info["duration_seconds"],
                "return_code": run_info["return_code"],
            },
            "agent": {
                "llm_model": OLLAMA_MODEL,
                "temperature": TEMPERATURE,
                "overrides_proposed": estado["overrides"],
                "overrides_accepted": estado["overrides_aceptados"],
                "validation_errors": estado["errores_validacion"],
                "final_config": config,
            },
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "packages": {
                    nombre: pkg_version(nombre)
                    for nombre in ["langchain", "langchain-core", "langchain-ollama", "ollama", "xmltodict", "jsonschema"]
                },
            },
        },
    }

    # Comprobamos que el resultado cumple el contrato antes de guardarlo
    jsonschema.validate(findings, FINDINGS_SCHEMA)
    Path(FINDINGS_PATH).write_text(json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8")

    # Fichero de hashes en formato compatible con 'sha256sum -c'
    lineas = [f"{a['hash']['sha256']}  {a['path']}" for a in artefactos]
    lineas.append(f"{sha256_file(FINDINGS_PATH)}  {FINDINGS_PATH}")
    Path(HASHES_PATH).write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return findings
