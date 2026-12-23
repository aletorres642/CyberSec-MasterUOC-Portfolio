# CyberSec-MasterUOC-Portfolio

Selección de laboratorios prácticos, arquitectura de red y bastionado de sistemas del **Máster en Ciberseguridad y Privacidad (UOC)**, especialidad de Sistemas.

> No es un volcado de todas las prácticas del máster: solo incluyo las más representativas. El repositorio se va ampliando a medida que avanzo.

## Prácticas destacadas

| Práctica | Qué demuestra | Herramientas |
|---|---|---|
| [**Fundamentos de Ciberseguridad · PR3 Ataques**](./Fundamentos%20de%20Ciberseguridad/PR3-Ataques) | Auditoría completa de una red hostil emulada: reconocimiento, crackeo WPA2, fuerza bruta SSH y SMB, LFI, escalada de privilegios, web shell con RCE y pivoting mediante túnel SOCKS hacia una red interna. 20 tareas documentadas con evidencias. | Kathará, Docker, Kali Linux, Nmap, fping, Aircrack-ng, Hydra, John the Ripper, Gobuster, ffuf, Metasploit, smbclient, proxychains4 |
| [**Fundamentos de Ciberseguridad · PR4 Ciberdefensa**](./Fundamentos%20de%20Ciberseguridad/PR4_Ciberdefensa) | Bastionado y monitorización de un servidor web en Docker: auditoría con Lynis, SSH reforzado (clave pública y acceso por grupo), cortafuegos con iptables, bloqueo de fuerza bruta con fail2ban y de DoS con mod_evasive, IDS/IPS con Suricata, WAF con ModSecurity, actualización de Apache y captura de tráfico para análisis. | Lynis, OpenSSH, iptables, fail2ban, Suricata, ModSecurity, tcpdump, Wireshark, Nmap, Docker |
| [**Seguridad y Pentesting de Servidores de Datos · PEC 1**](./Seguridad%20y%20Pentesting%20de%20Servidores%20de%20Datos/PEC1_Bastionado_DB) | Bastionado de MariaDB y MongoDB sobre Ubuntu Server: TLS, RBAC, cifrado en reposo y a nivel de columna, auditoría, restricción por IP, copias de seguridad cifradas. Incluye el diseño de la arquitectura segura de una plataforma de telemedicina (RGPD). | MariaDB, MongoDB, OpenSSL, GPG |
| [**Seguridad y Pentesting de Servidores de Datos · PRAC 1 Ataques**](./Seguridad%20y%20Pentesting%20de%20Servidores%20de%20Datos/PRAC1_Ataques_Servidores_Datos) | Ataques a servidores de datos sobre un entorno Docker: inyección SQL manual (booleana, errores, `UNION`, extracción de esquemas y usuarios) y automatizada, bypass de un formulario de login con filtros y lectura de ficheros mediante path traversal. | SQLmap, MariaDB, Docker, navegador y peticiones HTTP manuales |
| [**Seguridad y Pentesting de Servidores de Datos · PRAC 2 Blind SQL e inyección NoSQL**](./Seguridad%20y%20Pentesting%20de%20Servidores%20de%20Datos/PRAC2_BlindSQL_NoSQL) | Blind SQL sobre un entorno Docker con MariaDB donde la aplicación no muestra datos ni errores: comprobación de por qué fallan `UNION` y la inyección por errores, detección con tres herramientas, extracción de la tabla de usuarios con un script propio en Python y corrección con consultas parametrizadas y validación de entrada. También inyección NoSQL con el operador `$ne` contra un login PHP con MongoDB, y su mitigación validando el tipo de los datos. | SQLmap, Ghauri, jSQL Injection, Python, MariaDB, MongoDB, PHP, Docker |
| [**IA aplicada a la Ciberseguridad · PR1 Limpieza de datos**](./IA%20aplicada%20a%20la%20Ciberseguridad/PR1_Limpieza_Datos) | Limpieza y análisis exploratorio de 11.775 eventos de tráfico web y diseño de reglas heurísticas para detectar fuerza bruta, escaneo de vulnerabilidades, inyecciones y micro-DDoS. | Python, pandas, NumPy, matplotlib, seaborn, Jupyter |
| [**IA aplicada a la Ciberseguridad · PR2 Detección de intrusiones**](./IA%20aplicada%20a%20la%20Ciberseguridad/PR2_Deteccion_Intrusiones) | Detector de intrusiones binario con Random Forest sobre 8.000 flujos de red sintéticos (tráfico normal y cuatro familias de ataque): preprocesado con pipeline, división estratificada, búsqueda de 72 combinaciones de hiperparámetros con validación cruzada e importancia de variables por permutación. | Python, scikit-learn, pandas, matplotlib, Jupyter |
| [**IA aplicada a la Ciberseguridad · PR3 Agente con LLM local**](./IA%20aplicada%20a%20la%20Ciberseguridad/PR3_Agente_LLM_Local) | Agente de seguridad con un modelo de lenguaje local: el LLM solo propone ajustes en JSON para un escaneo Nmap, el agente los valida con reglas estrictas y es la herramienta quien ejecuta el escaneo contra OWASP Juice Shop. El resultado se normaliza a un `findings.json` con hashes SHA-256 para garantizar su integridad. | Python, LangChain, Ollama (llama3.1:8b), Nmap, Docker, OWASP Juice Shop, jsonschema |
| [**Privacidad · PR1 Publicación de datos**](./Privacidad/PR1_Publicacion_Datos) | Análisis del riesgo de reidentificación al publicar datos de un hospital y anonimización de un conjunto de datos con jerarquías de generalización, k-anonimato y otros modelos de privacidad, buscando el equilibrio entre privacidad y pérdida de información. | ARX Data Anonymization Tool |
| [**Privacidad · PR2 Subasta digital segura y ZKP**](./Privacidad/PR2_Subasta_Digital_ZKP) | Diseño de un protocolo de subasta de sobre cerrado que oculta las ofertas hasta el cierre y evita que se puedan cambiar, primero con compromisos basados en hash y después con firma digital contra la suplantación. Segunda parte: protocolo de conocimiento cero para demostrar que un mapa tiene una 3-coloración sin revelarla, con compromisos, desafío sobre una arista y permutación de colores en cada ronda. | Funciones hash, compromisos criptográficos, firma digital, pruebas de conocimiento cero (ZKP) |

## Herramientas y tecnologías

- **Pentesting y redes**: SQLmap, Ghauri, jSQL Injection, Nmap, Metasploit, Hydra, John the Ripper, Aircrack-ng, Gobuster, ffuf, proxychains4, túneles SSH
- **Bastionado y bases de datos**: MariaDB, MongoDB, OpenSSL, GPG
- **Defensa y monitorización**: Lynis, fail2ban, iptables, Suricata (IDS/IPS), ModSecurity, mod_evasive, tcpdump, Wireshark
- **Entornos de laboratorio**: Kathará, Docker, Kali Linux, Ubuntu Server
- **Análisis de datos**: Python, pandas, NumPy, scikit-learn, matplotlib, seaborn, Jupyter Notebook
- **IA aplicada a la seguridad**: LangChain, Ollama (llama3.1:8b), jsonschema, OWASP Juice Shop
- **Privacidad y anonimización**: ARX Data Anonymization Tool, compromisos con hash, firma digital, pruebas de conocimiento cero (ZKP)

## Aviso

Todas las pruebas se han realizado en entornos de laboratorio controlados, con fines exclusivamente académicos.

## Autor

**Alejandro Torres** · [GitHub](https://github.com/aletorres642)
