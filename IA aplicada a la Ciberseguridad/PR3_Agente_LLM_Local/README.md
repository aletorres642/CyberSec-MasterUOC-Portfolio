# PR3. Agente inteligente con LLM local

Agente de seguridad (Agente 1, Scanner) que usa un modelo de lenguaje local servido por Ollama. El modelo solo propone ajustes para un escaneo Nmap, el agente los valida y es la herramienta `nmap_tool` quien ejecuta el escaneo contra OWASP Juice Shop (`127.0.0.1:3000`). El XML resultante se normaliza a `findings.json`.

- `informe/`: informe de la práctica en Markdown
- `evidencias/`: capturas numeradas en el orden del informe
- `src/`: código del agente (propuesta del LLM, validación, herramienta Nmap, normalización)
- `scripts/`: pruebas sueltas de cada módulo
- `artifacts/`: resultados de la ejecución final (XML de Nmap, `findings.json`, registro del LLM y hashes SHA-256)
- `logs/`: registro de la ejecución y de los comandos lanzados

Para ejecutarlo hace falta Nmap, Ollama con `llama3.1:8b` y Juice Shop en marcha. Desde esta carpeta:

```bash
pip install -r requirements.txt
python -m src.agent1
```
