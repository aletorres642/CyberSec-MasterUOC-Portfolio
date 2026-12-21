import json

from src.llm_proposal import propose_overrides

overrides = propose_overrides()
print("Ajustes propuestos por el LLM:")
print(json.dumps(overrides, indent=2, ensure_ascii=False))
