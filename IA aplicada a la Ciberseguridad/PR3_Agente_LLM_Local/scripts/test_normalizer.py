import json
from pathlib import Path

from src.nmap_tool import BASE_CONFIG, RUN_INFO_PATH
from src.normalizer import normalizar

run_info = json.loads(Path(RUN_INFO_PATH).read_text(encoding="utf-8"))
llm_log = json.loads(Path("artifacts/agent1_llm_log.json").read_text(encoding="utf-8"))
overrides = llm_log[-1]["overrides"]

estado = {
    "overrides": overrides,
    "config_final": {**BASE_CONFIG, **overrides},
    "overrides_aceptados": True,
    "errores_validacion": [],
    "resultado_nmap": run_info,
}
findings = normalizar(estado)
print("findings.json generado y validado contra el contrato")
print("Servicios:", json.dumps(findings["services"], ensure_ascii=False))
print("Issues:", json.dumps(findings["issues"], ensure_ascii=False))
