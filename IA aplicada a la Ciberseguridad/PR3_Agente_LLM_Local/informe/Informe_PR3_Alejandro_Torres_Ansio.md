# Informe PR3. Agente inteligente con LLM local

## Introducción

En esta práctica construyo un único agente de seguridad, el Agente 1 (Scanner), que trabaja con un modelo de lenguaje local servido por Ollama. El agente parte de una configuración base de Nmap y le pide al modelo que proponga ajustes en formato JSON. Después valida esos ajustes y solo entonces llama a la tool que ejecuta Nmap contra OWASP Juice Shop, que corre en un contenedor Docker en 127.0.0.1:3000. El modelo nunca ejecuta Nmap directamente. Por último, el resultado en XML se normaliza a un findings.json pensado para que lo pueda leer un futuro Agente 2.

Como framework de agentes elegí LangChain. Permite definir la herramienta de Nmap como una tool que el agente puede llamar y conectar con el modelo local de Ollama, y encaja con el flujo de la práctica, en el que el modelo solo propone ajustes y es el propio agente quien los valida y ejecuta la tool. Además, el material de la asignatura incluye un ejemplo de tool que escanea puertos con este framework, que puedo tomar como base. Descarté CrewAI porque está pensado para coordinar varios agentes y aquí solo hay uno. Como modelo uso llama3.1:8b, el mismo que aparece en el ejemplo del enunciado y que cabe en los 8 GB de memoria de mi GPU.

El informe sigue el orden en que fui trabajando. Primero explico cómo preparé el entorno, después cómo construí y ejecuté el agente y por último interpreto los resultados de findings.json. Para no alargar el informe, de cada módulo muestro solo los fragmentos clave. El código completo está en la carpeta `src/` de este repositorio.

## Tarea A: preparación del entorno

Preparé el entorno en un portátil con Windows 11, un i7-9750H, unos 32 GB de RAM y una NVIDIA RTX 2070 Max-Q de 8 GB. Repartí las herramientas de la siguiente manera. Docker Desktop, en Windows, se encarga de Juice Shop. Todo lo demás (Nmap, Ollama y Python) lo instalé dentro de Kali Linux sobre WSL2. Así el agente y el escáner corren en la misma máquina y 127.0.0.1 significa lo mismo para los dos.

Empecé comprobando Nmap en Kali, donde ya estaba instalado. La versión es la 7.991.

![01_nmap_version.png](../evidencias/01_nmap_version.png)

Después levanté Juice Shop desde PowerShell con el comando del enunciado, docker run --rm -p 3000:3000 bkimminich/juice-shop. Con docker ps comprobé que el contenedor estaba en marcha y publicando el puerto 3000.

![02_juiceshop_docker_ps.png](../evidencias/02_juiceshop_docker_ps.png)

Al abrir http://127.0.0.1:3000 en el navegador cargó la tienda correctamente.

![03_juiceshop_navegador.png](../evidencias/03_juiceshop_navegador.png)

Como el escaneo se lanzará desde Kali y no desde Windows, probé también el acceso desde ahí con curl -I http://127.0.0.1:3000 y obtuve un HTTP/1.1 200 OK, así que Kali llega al contenedor.

Para el LLM local instalé Ollama en Kali con su instalador oficial. Al intentar arrancar el servidor con ollama serve me dijo que el puerto 11434 ya estaba en uso. Con systemctl status ollama vi el motivo: el instalador había dejado Ollama como servicio del sistema, activo y habilitado, así que no hacía falta lanzar otro servidor.

![05_ollama_servicio.png](../evidencias/05_ollama_servicio.png)

Descargué el modelo llama3.1:8b y comprobé con nvidia-smi que Kali ve la GPU con sus 8 GB de memoria. En ollama list aparece el modelo, de 4,9 GB.

![04_ollama_list.png](../evidencias/04_ollama_list.png)

Por último preparé el proyecto. Creé la carpeta pr3_agente con las subcarpetas src, scripts, logs, artifacts y misc, y dentro un entorno virtual con python3 -m venv, usando el Python 3.13.15 de Kali. En el requirements.txt puse langchain, langchain-ollama, xmltodict y jsonschema. Las dos últimas las necesitaré más adelante para convertir el XML de Nmap a JSON y para validar el contrato. Las versiones que se instalaron se ven en la captura.

![06_venv_dependencias.png](../evidencias/06_venv_dependencias.png)

Para dejar probado el framework escribí un script mínimo que conecta LangChain con el Ollama local, con temperatura 0, y le pide que responda solo OK. La respuesta fue correcta, así que la conexión entre el framework y el modelo funciona.

El script es `scripts/test_langchain_ollama.py`.

![07_prueba_langchain_ollama.png](../evidencias/07_prueba_langchain_ollama.png)

## Tarea B: Agente 1 (Scanner)

### B.1 Tool de Nmap con configuración base

Empecé por la tool de Nmap, que es la pieza que ejecuta el escaneo. Es una función de Python, `src/nmap_tool.py`, que LangChain convierte en tool con el decorador @tool. Así el agente podrá llamarla y el framework toma su descripción del docstring. La tool no llama al LLM. Solo construye el comando de Nmap a partir de unos parámetros y lo ejecuta.

La configuración base es la que indica el enunciado y la guardo en el propio fichero como valores por defecto de la tool: host 127.0.0.1, puerto 3000, -sV activado, host-timeout de 120 s, un máximo de un reintento y salida en artifacts/nmap.xml. Además, la tool comprueba siempre que el host sea 127.0.0.1 y el puerto 3000 y lanza un error en caso contrario, de forma que aunque le llegaran otros valores no escanearía nada fuera del contenedor. El comando se construye como una lista de argumentos y se ejecuta sin pasar por una shell, con un tiempo máximo de 150 s por si Nmap se quedara colgado. Tras cada ejecución guarda en artifacts/nmap_run_info.json el comando exacto, la versión de Nmap, el código de retorno y las marcas de tiempo, y añade una línea a logs/commands.log. El código completo está en `src/nmap_tool.py`.

Antes de meter el modelo en medio quise comprobar que la tool funciona por sí sola. Escribí un script, `scripts/test_nmap_tool.py`, que la llama directamente con su configuración base, sin LLM, y lo ejecuté desde la raíz del proyecto con `python -m scripts.test_nmap_tool`.

Nmap terminó con código de retorno 0 y sin errores en stderr, tras 11,55 segundos. El comando que ejecutó fue nmap -sV -p 3000 --host-timeout 120s --max-retries 1 -oX artifacts/nmap.xml 127.0.0.1 y la versión registrada es la 7.991.

![08_prueba_tool_nmap.png](../evidencias/08_prueba_tool_nmap.png)

Después comprobé con ls que se habían creado `artifacts/nmap.xml` (3774 bytes) y `artifacts/nmap_run_info.json`, y que `logs/commands.log` contenía la línea con el comando ejecutado y su código de retorno. Las marcas de tiempo que guarda la tool están en UTC, por eso ls, que usa la hora local, muestra una hora más (14:57 frente a 13:57).

### B.2 Propuesta de ajustes del LLM

La consulta al modelo la hace el módulo `src/llm_proposal.py`. Se conecta con Ollama a través de LangChain (ChatOllama) y toma la dirección del servidor y el modelo de las variables de entorno `OLLAMA_BASE_URL` y `OLLAMA_MODEL`, con http://127.0.0.1:11434 y llama3.1:8b como valores por defecto. Uso temperatura 0, dentro del rango de 0 a 0,2 que pide el enunciado, para que la respuesta sea lo más determinista posible. Añadí también `format="json"` para que Ollama fuerce una salida en JSON.

El prompt es corto y controlado, en inglés como el que recomienda el enunciado, y va dividido en un mensaje de sistema y otro de usuario. El de usuario se genera a partir de la configuración base de la tool, así que los valores no están escritos en dos sitios. Dice de qué se parte, los límites que no se pueden superar y el formato del JSON que espero de vuelta. El modelo no recibe ninguna orden de ejecutar nada, solo propone ajustes. Si su respuesta no fuera un JSON válido, el código devuelve None y deja que sea el agente quien decida qué hacer en el paso de validación. Cada consulta se guarda en `artifacts/agent1_llm_log.json` con su timestamp, el modelo, la temperatura, el prompt, la respuesta en bruto y los overrides. El código completo está en `src/llm_proposal.py`.

Para probar esta parte por separado, sin Nmap, hice un script que solo consulta al modelo (`scripts/test_llm_proposal.py`). El modelo propuso mantener el host 127.0.0.1 y el puerto 3000, reducir el host_timeout a 90s y dejar max_retries en 1 y use_sV en true. Es un valor por debajo del límite de 120 s, aunque la comprobación formal la hace el agente en el paso siguiente.

![09_prueba_llm_propuesta.png](../evidencias/09_prueba_llm_propuesta.png)

En el log que se generó aparecen el timestamp, el modelo llama3.1:8b, la temperatura 0, el prompt, la respuesta en bruto y los overrides. La respuesta en bruto coincide con los overrides, así que el modelo devolvió directamente un JSON limpio.

![10_agent1_llm_log_prueba.png](../evidencias/10_agent1_llm_log_prueba.png)

### B.3 Validación de los ajustes y llamada a la tool

La validación está en `src/validation.py`. Funciona con una lista blanca, de modo que el LLM solo puede proponer cinco claves (`host`, `port`, `host_timeout`, `max_retries` y `use_sV`) y cualquier otra, como un flag extra de Nmap, se rechaza. Sobre esas claves compruebo lo que pide el enunciado: el host tiene que ser exactamente 127.0.0.1, el puerto exactamente 3000 y un entero de verdad, el `host_timeout` debe tener formato de número seguido de s y valer entre 1 y 120, `max_retries` debe ser un entero entre 0 y 1, y `use_sV` tiene que ser true o false. Si falla cualquiera de las comprobaciones rechazo todos los cambios y uso la configuración base, que es la primera de las dos opciones que da el enunciado. Así nunca se ejecuta un escaneo con una mezcla de valores buenos y dudosos. Si todo es correcto, fusiono la configuración base con los ajustes propuestos. El código completo está en `src/validation.py`.

Para comprobar que la validación hace su trabajo escribí un script que le pasa un caso correcto y siete incorrectos (otro host, otro puerto, un timeout demasiado alto, un timeout con formato raro, demasiados reintentos, una clave no permitida y una respuesta que no es un objeto JSON), sin usar el LLM ni Nmap (`scripts/test_validation.py`, que se ejecuta con `python -m scripts.test_validation`).

Solo se acepta el caso válido. Los otros siete se rechazan, cada uno con su motivo, y en todos ellos la configuración final vuelve a ser la base (host-timeout de 120s).

![11_prueba_validacion.png](../evidencias/11_prueba_validacion.png)

Con la validación lista monté el Agente 1 en `src/agent1.py`. Es una cadena de LangChain con pasos encadenados con el operador |. En el primero el LLM propone los ajustes, en el segundo el agente los valida y en el tercero llama a la tool de Nmap con la configuración final. El modelo no tiene acceso a la tool, así que no puede ejecutar Nmap por su cuenta.

Lo ejecuté con `python -m src.agent1`. El LLM volvió a proponer un `host_timeout` de 90s, la validación aceptó los ajustes y la tool ejecutó Nmap con el comando nmap -sV -p 3000 --host-timeout 90s --max-retries 1 -oX artifacts/nmap.xml 127.0.0.1, que terminó con código de retorno 0. Esta ejecución todavía no normaliza el resultado, eso lo añado en el apartado siguiente.

![12_ejecucion_agente_b3.png](../evidencias/12_ejecucion_agente_b3.png)

### B.4 Normalización del XML a findings.json

Antes de escribir el normalizador abrí `artifacts/nmap.xml` para ver qué había de verdad en él, y me llamaron la atención tres cosas. La primera es que Nmap no identificó el servicio como HTTP. En la etiqueta service aparece `name="ppp"` con `method="table"` y `conf="3"`, y no hay producto ni versión. Según la documentación de Nmap, `method="table"` significa que el nombre se buscó en su fichero nmap-services solo a partir del número de puerto y el protocolo, y que ese tipo de búsqueda recibe una confianza de 3. Es decir, ppp es la etiqueta que Nmap tiene para el puerto 3000 y no el resultado de una detección. Además, la etiqueta incluye un `servicefp` con las respuestas que recibió, entre las que se reconocen cabeceras HTTP de Juice Shop. La segunda es que el comando que Nmap guardó en el XML, `/usr/lib/nmap/nmap --privileged -sV ...`, no coincide exactamente con el que lanzó mi tool, porque lleva la ruta completa y un `--privileged` que no puse yo, y el escaneo figura de tipo syn. La tercera es que el XML no trae sistema operativo, algo normal porque no usé `-O`.

Con esto decidí que findings.json refleje lo que Nmap dice sin corregirlo. El servicio queda como ppp con producto y versión unknown, y lo anoto en issues como un aviso informativo. En meta guardo los dos comandos, el de la tool y el que registró Nmap, y el sistema operativo como unknown. La URL del objetivo, http://127.0.0.1:3000, la construyo a partir de la configuración del laboratorio (Juice Shop es una aplicación web y ya comprobé con curl que responde) y no a partir del nombre del servicio que da Nmap. A los campos básicos del contrato añadí otros que pueden ser útiles a un agente posterior, como el protocolo, el método de detección y la confianza de cada servicio, las marcas de tiempo del escaneo y de la ejecución, la decisión del agente sobre los ajustes del LLM y las versiones de Python y de las librerías.

El módulo `src/normalizer.py` lee el XML con xmltodict, calcula los SHA256 con hashlib y, antes de guardar el resultado, lo valida con jsonschema contra un esquema que contiene los campos básicos del contrato. Como un fichero no puede contener su propio hash, los de nmap.xml, nmap_run_info.json y agent1_llm_log.json van dentro de findings.json, y esos tres más el del propio findings.json van además en `artifacts/SHA256SUMS.txt`, un fichero que se puede comprobar con `sha256sum -c`. El código completo está en `src/normalizer.py`.

Al agente le añadí un cuarto paso que llama al normalizador y unos mensajes con la hora UTC de cada paso, para que quede registrado el orden de ejecución:

```python
# src/agent1.py: el agente es una cadena de cuatro pasos de LangChain
agente1 = (RunnableLambda(paso_proponer) | RunnableLambda(paso_validar)
           | RunnableLambda(paso_escanear) | RunnableLambda(paso_normalizar))
```

Antes de la ejecución final moví los ficheros de mis pruebas anteriores a `misc/pruebas`, sin borrarlos, para que los artefactos que entrego sean solo los de esta ejecución. Lancé el agente con `python -m src.agent1 2>&1 | tee logs/agent1_run.log`, de modo que la salida queda también guardada en un log. La salida muestra el orden de ejecución. A las 14:29:33 (UTC) arranca el agente y a las 14:29:45 el LLM propone un host_timeout de 90s. La validación acepta los ajustes, Nmap se ejecuta entre las 14:29:45 y las 14:29:57 con código de retorno 0 y a las 14:29:57 se genera findings.json.

![13_ejecucion_agente_final.png](../evidencias/13_ejecucion_agente_final.png)

En la carpeta artifacts aparecen nmap.xml, nmap_run_info.json, agent1_llm_log.json, findings.json y SHA256SUMS.txt, y en logs el agent1_run.log y el commands.log.

![14_nmap_xml_generado.png](../evidencias/14_nmap_xml_generado.png)

El principio del propio nmap.xml muestra la versión de Nmap y el comando con el que quedó registrado el escaneo:

![14b_nmap_xml_contenido.png](../evidencias/14b_nmap_xml_contenido.png)

Este es el findings.json que se generó:

![15_findings_json.png](../evidencias/15_findings_json.png)

Y estos son los hashes SHA256 de los artefactos:

![16_hashes_sha256.png](../evidencias/16_hashes_sha256.png)

Con `sha256sum -c` comprobé que los cuatro ficheros coinciden con los hashes guardados:

![16b_sha256_verificacion.png](../evidencias/16b_sha256_verificacion.png)

## Interpretación de los resultados

Este apartado recoge mi lectura de `artifacts/findings.json`, campo por campo, tal y como quedó en la ejecución final.

En `target` aparece el host 127.0.0.1 y la URL http://127.0.0.1:3000, que es donde corre Juice Shop. El escaneo se hizo solo contra ese objetivo, como pide el enunciado.

En `services` hay una única entrada. El puerto 3000/tcp figura como abierto, pero Nmap le pone el nombre ppp y no informa de producto ni de versión, que quedan como unknown. Esto no significa que ahí corra un servicio PPP. Como vi al abrir el XML, el método de detección es table y la confianza es 3, es decir, Nmap solo ha buscado el número de puerto en su lista de servicios conocidos y no ha identificado el servicio de verdad. Sé que el puerto 3000 es una aplicación web porque lo comprobé con el navegador y con curl, y porque el servicefp del XML contiene cabeceras HTTP de Juice Shop. Por eso no corrijo el resultado dentro de findings.json y dejo reflejado lo que Nmap dice. No he comprobado por qué Nmap no llegó a identificar el servicio con -sV, así que no me atrevo a dar una causa.

En `issues` hay un solo aviso, de gravedad info, que indica que el servicio no quedó identificado del todo. No aparece ninguna vulnerabilidad porque el escaneo solo mira puertos y servicios y no prueba fallos. Prefiero no inventar hallazgos que el resultado no respalda.

En `artifacts` figuran nmap.xml, nmap_run_info.json y agent1_llm_log.json, cada uno con su SHA256. El hash de findings.json no puede ir dentro de sí mismo, así que está en `SHA256SUMS.txt`. Con `sha256sum -c` comprobé que los cuatro ficheros coinciden, de modo que se puede verificar que no se han modificado desde la ejecución.

En `meta` queda el rastro de la ejecución. La versión de Nmap es la 7.991 y el sistema operativo figura como unknown porque no lancé el escaneo con -O. Aparecen también los dos comandos, el de mi tool y el que Nmap guardó en el XML, que solo se diferencian en la ruta completa y en el `--privileged` que añade Nmap. Los tiempos son coherentes con el log de la ejecución. El LLM propuso el host_timeout de 90s, la validación lo aceptó y Nmap tardó unos 11,5 segundos, bastante por debajo de ese límite. Además guardo la decisión del agente (ajustes propuestos, aceptados y configuración final) y las versiones de Python y de las librerías, para que se pueda reproducir.

## Conclusiones

He construido el Agente 1 con LangChain y un modelo local de Ollama (llama3.1:8b) y lo he ejecutado de principio a fin contra Juice Shop. El flujo funciona como pide el enunciado. El LLM propone ajustes en JSON, el agente los valida con una lista blanca, la tool ejecuta Nmap solo contra 127.0.0.1:3000 y el XML resultante se normaliza a un findings.json que cumple el contrato y se valida con un esquema. Todo queda registrado en logs y con hashes SHA256 que se pueden comprobar.

De la práctica me quedo con que el modelo solo propone y que las decisiones importantes las toma código normal. En mi ejecución el modelo sugirió un host_timeout de 90s, que la validación aceptó, pero las pruebas de validación muestran que cualquier otro valor fuera de los límites habría sido rechazado y se habría usado la configuración base.

El resultado del escaneo tiene una limitación que he dejado a la vista en lugar de corregirla. Nmap no llegó a identificar el servicio del puerto 3000 y lo etiquetó como ppp por el número de puerto, sin producto ni versión. Por eso findings.json refleja lo que Nmap dijo y lo marca con un aviso informativo. Tampoco hay sistema operativo porque no usé -O, ni vulnerabilidades, porque este agente solo hace el reconocimiento inicial.

El findings.json queda listo para que lo lea un futuro Agente 2, con los campos básicos del contrato y algunos más sobre la confianza de la detección, los tiempos y la decisión del agente.