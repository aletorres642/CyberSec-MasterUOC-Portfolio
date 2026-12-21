import json

from src.nmap_tool import nmap_scan

# .invoke({}) ejecuta la tool con sus valores por defecto (la configuración base)
resultado = nmap_scan.invoke({})
print(json.dumps(resultado, indent=2, ensure_ascii=False))
