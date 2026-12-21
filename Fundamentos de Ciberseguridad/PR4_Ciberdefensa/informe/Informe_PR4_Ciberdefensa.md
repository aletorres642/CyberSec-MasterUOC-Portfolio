# Informe PR4. Ciberdefensa

Antes de empezar con las tareas, he preparado el laboratorio en mi máquina virtual. He creado una carpeta para el reto y, dentro, el archivo `lab.conf` con los datos que indica el enunciado y mis datos de alumno. En él se define una sola máquina, holonet, a partir de la imagen `holonet:latest`. Después he arrancado el laboratorio con `sudo kathara lstart --noterminals`.

![R4_00_inicio_laboratorio.png](../evidencias/R4_00_inicio_laboratorio.png)

Una vez arrancado, me he conectado a la máquina con `sudo kathara connect holonet`. Al cambiar el indicador de la terminal a `root@holonet` he comprobado que ya estaba dentro, trabajando como usuario root.

![R4_00_inicio_laboratorio_b.png](../evidencias/R4_00_inicio_laboratorio_b.png)

Con el laboratorio listo, he empezado por auditar la propia máquina con Lynis. Es una herramienta que revisa el sistema desde dentro, parecida a los escáneres de vulnerabilidades basados en máquina que he estudiado. Dentro de holonet he actualizado la lista de paquetes con `apt update` y la he instalado con `apt install -y lynis sudo`. La versión instalada es la 3.0.7.

![R4_T1_01_instalacion_lynis.png](../evidencias/R4_T1_01_instalacion_lynis.png)

Después he lanzado la auditoría con `sudo lynis audit system`. En el apartado de resultados han aparecido dos Warnings. El primero, PKGS-7392, avisa de que hay paquetes vulnerables, y el segundo, LOGG-2138, de que klogd no se está ejecutando.

![R4_T1_02_warnings_antes.png](../evidencias/R4_T1_02_warnings_antes.png)

En el resumen final he visto que el hardening index era de 56, que se habían realizado 244 tests y que el fichero report data está en `/var/log/lynis-report.dat`.

![R4_T1_03_resumen_antes.png](../evidencias/R4_T1_03_resumen_antes.png)

Para solucionar el primer Warning he actualizado los paquetes instalados con `apt upgrade -y`. Ya durante la instalación de Lynis se veía que había 84 paquetes sin actualizar, y mantener el software al día es una de las medidas de bastionado de equipos. Al terminar, he vuelto a ejecutar `apt upgrade` para comprobar que no quedaba ninguno pendiente.

![R4_T1_04_actualizacion.png](../evidencias/R4_T1_04_actualizacion.png)

Como un escáner de este tipo solo refleja el estado del sistema en el momento en que se ejecuta, he repetido la auditoría. Esta vez el Warning PKGS-7392 ya no aparece y solo queda el de klogd, que el enunciado indica que podemos obviar.

![R4_T1_05_warnings_despues.png](../evidencias/R4_T1_05_warnings_despues.png)

El resto de datos no ha cambiado: el hardening index sigue en 56, con 244 tests y el mismo fichero report data. Así que la actualización ha resuelto el aviso, aunque no ha modificado la puntuación.

![R4_T1_06_resumen_despues.png](../evidencias/R4_T1_06_resumen_despues.png)

Las páginas enlazadas en cada Warning me han ayudado a entender qué pasaba. En el caso de PKGS-7392, había paquetes instalados con fallos conocidos para los que ya existía una actualización, así que la solución era actualizar el sistema, que es lo que he hecho con `apt update` y `apt upgrade -y`. Tras repetir la auditoría, el aviso ha desaparecido.
El segundo, LOGG-2138, indica que no se está ejecutando klogd, el servicio que recoge los mensajes del kernel, y que por eso se podrían perder en los registros. En la auditoría tampoco ha aparecido ningún otro servicio de registro activo. Este aviso no lo he solucionado, ya que el enunciado permite obviarlo.

La auditoría también mostraba varias sugerencias sobre el servidor OpenSSH, así que el siguiente paso ha sido ajustar su configuración en `/etc/ssh/sshd_config`. Antes he guardado una copia del fichero y he añadido las opciones nuevas al principio, porque sshd se queda con el primer valor que encuentra de cada una. He desactivado `AllowTcpForwarding` para que no se puedan redirigir puertos a través de SSH, he subido `LogLevel` a `VERBOSE` para que se registre más información y he bajado `MaxAuthTries` a 3, que limita los intentos de autenticación por conexión. También he dejado `MaxSessions` en 2, que limita las sesiones abiertas en una misma conexión, he puesto `PermitRootLogin` en `no` para que root no pueda entrar por SSH y he desactivado `X11Forwarding`, que sirve para reenviar ventanas gráficas. Después he revisado la sintaxis con `sshd -t`, he reiniciado el servicio y he comprobado con `sshd -T` que los valores se habían aplicado.

![R4_T2_01_config_sshd.png](../evidencias/R4_T2_01_config_sshd.png)

Al repetir la auditoría, las seis opciones que pedía el enunciado aparecen con un OK.

![R4_T2_02_openssh_ok.png](../evidencias/R4_T2_02_openssh_ok.png)

Para los registros, he seguido la pista del enunciado. En el host, el valor `net.netfilter.nf_log_all_netns` estaba a 0 y lo he puesto a 1.

![R4_T2_03_sysctl_host.png](../evidencias/R4_T2_03_sysctl_host.png)

Dentro de holonet he instalado el paquete `rsyslog` y he ejecutado `rsyslogd`.

![R4_T2_04_rsyslog.png](../evidencias/R4_T2_04_rsyslog.png)

En mi primera prueba la conexión SSH al puerto 22 fue rechazada. Con `sshd -T` y `ss` he visto que en holonet el servidor escucha en el puerto 4004.

![R4_T2_05_puerto_ssh.png](../evidencias/R4_T2_05_puerto_ssh.png)

Con ese dato, desde el host he intentado conectarme con `ssh -p 4004 atorresans@172.17.0.2`, usando mi usuario de la UOC y una contraseña inventada. La conexión ha fallado con el mensaje `Permission denied`.

![R4_T2_06_ssh_fallido.png](../evidencias/R4_T2_06_ssh_fallido.png)

Por último, he buscado mi usuario en `/var/log/auth.log`. El intento desde el host aparece como `Invalid user atorresans` y `Failed password`, con origen en la dirección 172.17.0.1. En el mismo registro salen también las pruebas que hice antes desde la propia holonet, con la dirección 172.17.0.2.

![R4_T2_07_log.png](../evidencias/R4_T2_07_log.png)

Además, quería que por SSH solo pudieran entrar los usuarios de un grupo concreto. Primero lo he preparado en el sistema: he creado el grupo con `groupadd sshusers` y he añadido al usuario pilot con `usermod -aG sshusers pilot`, que lo suma al grupo sin quitarle los que ya tenía. Con `id pilot`, antes y después, he comprobado que ahora pertenece a `sshusers`.

![R4_T3_01_grupo.png](../evidencias/R4_T3_01_grupo.png)

Después, en `/etc/ssh/sshd_config` he añadido la línea `AllowGroups sshusers`, de modo que el servidor rechaza a cualquier usuario que no esté en ese grupo. He revisado la sintaxis con `sshd -t`, he reiniciado el servicio y con `sshd -T` he visto que el cambio se había aplicado.

![R4_T3_02_allowgroups.png](../evidencias/R4_T3_02_allowgroups.png)

Para terminar, he repetido la auditoría de Lynis, donde la opción `AllowGroups` ya aparece como `FOUND`, cuando antes salía como `NOT FOUND`.

![R4_T3_03_config_ssh.png](../evidencias/R4_T3_03_config_ssh.png)

Para evitar ataques de fuerza bruta contra las contraseñas, el siguiente cambio ha sido usar autenticación con clave pública. Desde el host he generado el par de claves con `ssh-keygen -t rsa -b 4096`. He elegido RSA porque es el algoritmo de clave pública más utilizado y el más compatible, con un tamaño de 4096 bits para que sea difícil de atacar. Además, he protegido la clave privada con una passphrase, de forma que si alguien robara el fichero no podría usarlo sin conocerla.

![R4_T4_01_generar_clave.png](../evidencias/R4_T4_01_generar_clave.png)

Después he copiado la clave pública al usuario pilot de holonet con `ssh-copy-id`, indicando el puerto 4004. En este paso todavía he tenido que escribir la contraseña de pilot, y el comando ha confirmado que se había añadido una clave.

![R4_T4_02_copiar_clave.png](../evidencias/R4_T4_02_copiar_clave.png)

Una vez copiada, en el servidor he añadido `PasswordAuthentication no` en `/etc/ssh/sshd_config` y he reiniciado SSH. Con `sshd -T` he comprobado que la autenticación con clave pública está activa y que la autenticación con contraseña y la interactiva por teclado están desactivadas.

![R4_T4_03_config_password.png](../evidencias/R4_T4_03_config_password.png)

Como prueba final, desde el host me he conectado con `ssh -i ~/.ssh/id_rsa_pilot -p 4004 pilot@172.17.0.2`. He podido entrar usando la clave, sin escribir la contraseña de pilot.

![R4_T4_04_conexion_clave.png](../evidencias/R4_T4_04_conexion_clave.png)

En `/var/log/auth.log` de holonet aparece la línea `Accepted publickey for pilot`, con origen en el host (172.17.0.1) y la misma huella que la clave que había generado. También salen dos líneas `Failed publickey` anteriores, que corresponden al momento de copiar la clave: `ssh-copy-id` la prueba antes de instalarla para saber si ya estaba.

![R4_T4_05_log_clave.png](../evidencias/R4_T4_05_log_clave.png)

Con SSH ya configurado, he querido enterarme de cualquier cambio que se haga en su carpeta de configuración, `/etc/ssh`. Para ello he instalado el paquete `inotify-tools`, que incluye la herramienta `inotifywait`.

![R4_T5_01_instalacion_inotify.png](../evidencias/R4_T5_01_instalacion_inotify.png)

Antes de arrancarla he tenido que crear el fichero de salida con `touch /root/ssh_monitor`, porque en el primer intento dio un error al no existir. Después la he ejecutado en modo daemon con `inotifywait -d -r -e modify,create,delete,move,attrib -o /root/ssh_monitor /etc/ssh`. Con esto vigila la carpeta y sus subcarpetas en segundo plano, y anota en el fichero las modificaciones, creaciones, borrados, movimientos y cambios de atributos. Con `pgrep` he comprobado que el proceso estaba en marcha.

![R4_T5_02_daemon.png](../evidencias/R4_T5_02_daemon.png)

Para probarlo, he añadido un comentario al final de `/etc/ssh/sshd_config` y he revisado con `sshd -t` que la configuración seguía siendo válida. En `/root/ssh_monitor` ha aparecido la línea `/etc/ssh/ MODIFY sshd_config`, así que el cambio se ha detectado y la palabra que lo indica es `MODIFY`.

![R4_T5_03_deteccion.png](../evidencias/R4_T5_03_deteccion.png)

A continuación he revisado el servidor DNS de holonet. Primero he anotado el estado inicial: el archivo /etc/resolv.conf estaba vacío, el archivo named.conf.options no tenía ninguna opción para ocultar la versión y en el registro de Lynis aparecía que la prueba de los servidores de nombres no se podía realizar completamente porque dig no estaba instalado.

![R4_T6_00_estado_inicial.png](../evidencias/R4_T6_00_estado_inicial.png)

Para comprobar qué información daba el servidor, he lanzado desde el host la consulta `dig @172.17.0.2 version.bind chaos txt`. La respuesta ha sido 9.18.39-0ubuntu0.22.04.8-Ubuntu, es decir, con una sola consulta he obtenido la versión de BIND y también que el sistema operativo es Ubuntu 22.04. Esta información facilita el trabajo de un atacante en la fase de vigilancia, ya que le permite buscar vulnerabilidades concretas para esa versión.

![R4_T6_01_version_expuesta.png](../evidencias/R4_T6_01_version_expuesta.png)

Para corregirlo, he hecho una copia de seguridad de /etc/bind/named.conf.options y he añadido dentro del bloque options la línea `version "no disponible";`. Después he comprobado la sintaxis con named-checkconf y he reiniciado el servicio.

![R4_T6_02_ocultar_version.png](../evidencias/R4_T6_02_ocultar_version.png)

Al repetir la misma consulta desde el host, el servidor ya solo responde "no disponible".

![R4_T6_03_version_oculta.png](../evidencias/R4_T6_03_version_oculta.png)

La segunda debilidad era la prueba de Lynis sobre disponer de al menos dos servidores de nombres que respondan. He instalado el paquete bind9-dnsutils, que incluye dig, y he configurado en /etc/resolv.conf dos servidores: el propio DNS de holonet (172.17.0.2) y, como servidor adicional, el de OpenDNS (208.67.222.222). He comprobado con dig que los dos resuelven el dominio [uoc.edu](http://uoc.edu).

Al principio había puesto el servidor local como 127.0.0.1, pero el registro de Lynis indicaba que se saltaba la prueba porque había un resolutor local en resolv.conf. Por eso lo he sustituido por la dirección IP de holonet, que corresponde al mismo servidor.

![R4_T6_04_resolv.png](../evidencias/R4_T6_04_resolv.png)

Por último, he vuelto a ejecutar Lynis y la prueba "Minimal of 2 responsive nameservers" aparece como OK.

![R4_T6_05_lynis_dns.png](../evidencias/R4_T6_05_lynis_dns.png)

Como otra medida contra los ataques de fuerza bruta, he usado fail2ban para bloquear las IP que acumulan intentos de conexión fallidos. He instalado en holonet los paquetes iptables y fail2ban, de manera que fail2ban pueda usar iptables como cortafuegos.

![R4_T7_01_instalacion.png](../evidencias/R4_T7_01_instalacion.png)

Para configurarlo he creado el archivo /etc/fail2ban/jail.local con una sección para sshd. He activado la jaula, he indicado el puerto 4004, que es donde escucha mi servidor SSH, el filtro sshd y el registro /var/log/auth.log. También he fijado un máximo de 3 intentos y un bloqueo de 300 segundos, es decir, 5 minutos.

![R4_T7_02_configuracion.png](../evidencias/R4_T7_02_configuracion.png)

Después he comprobado que rsyslog estaba en marcha, he arrancado el servicio y he consultado el estado de la jaula, que al principio no tenía ninguna IP bloqueada.

![R4_T7_03_servicio.png](../evidencias/R4_T7_03_servicio.png)

Para probarlo, desde el host he intentado conectarme varias veces con un usuario que no existe. Los tres primeros intentos han terminado con "Permission denied (publickey)" y en el cuarto la conexión ya ha sido rechazada con "Connection refused".

![R4_T7_04_bloqueo_host.png](../evidencias/R4_T7_04_bloqueo_host.png)

En el registro /var/log/fail2ban.log se ven los tres fallos detectados desde 172.17.0.1, la IP del host, y a continuación el bloqueo de esa IP. También aparece un intento aislado desde la propia holonet (172.17.0.2), que no llega al límite y no se bloquea. El estado de la jaula muestra la IP del host como bloqueada y en iptables aparece la cadena f2b-sshd con una regla REJECT para esa dirección sobre el puerto 4004.

![R4_T7_05_log_&_iptables.png](../evidencias/R4_T7_05_log__iptables.png)

Por último, he comprobado la duración del bloqueo. En el mismo registro, la IP 172.17.0.1 se bloquea a las 11:57:22 y se desbloquea a las 12:02:22, justo 5 minutos después.

![R4_T7_06_desbaneo.png](../evidencias/R4_T7_06_desbaneo.png)

Después he configurado el cortafuegos de holonet con iptables. Primero he comprobado la versión instalada (1.8.7), los puertos en escucha y las reglas que ya había, donde solo aparecía la cadena que había creado fail2ban.

![R4_T8_01_version_servicios.png](../evidencias/R4_T8_01_version_servicios.png)

Antes de añadir reglas he hecho un nmap de todos los puertos desde el host. Estaban abiertos los puertos 21, 53, 80, 139, 443, 445 y 4004.

![R4_T8_02_nmap_antes.png](../evidencias/R4_T8_02_nmap_antes.png)

En ese escaneo no aparecía el puerto 25 porque no había ningún servidor de correo instalado. Para poder comprobar también el servicio SMTP, he instalado Postfix, lo he arrancado y he verificado que escuchaba en el puerto 25.

![R4_T8_03_smtp.png](../evidencias/R4_T8_03_smtp.png)

A continuación he añadido las reglas en la cadena INPUT. He permitido el tráfico de la interfaz local y el de las conexiones ya establecidas, y he aceptado las conexiones TCP a los puertos 4004 (SSH), 25 (SMTP), 80 (HTTP) y 443 (HTTPS). Para el puerto 22 he puesto una regla LOG y después una regla REJECT. Como el prefijo del mensaje de LOG admite como máximo 29 caracteres, he repartido el texto "Conexión SSH al puerto 22 rechazada - atorresans" en dos reglas LOG seguidas. Por último, he cambiado la política por defecto de INPUT a DROP, de forma que el resto de puertos quedan cerrados. No he vaciado las reglas anteriores para no borrar la de fail2ban.

![R4_T8_04_reglas.png](../evidencias/R4_T8_04_reglas.png)

En el listado se ve que la regla ACCEPT de la interfaz local aparece dos veces, porque sin querer ejecuté ese comando dos veces. No afectaba al funcionamiento, pero he borrado la regla repetida con iptables -D INPUT 3 y he vuelto a listar las reglas.

![R4_T8_04_1_reglas.png](../evidencias/R4_T8_04_1_reglas.png)

Al repetir el nmap desde el host, solo aparecen abiertos los puertos 25, 80, 443 y 4004. El resto aparecen como filtrados, y hay uno que responde con port-unreach, que corresponde al puerto 22 con la regla REJECT.

![R4_T8_05_nmap_despues.png](../evidencias/R4_T8_05_nmap_despues.png)

También he comprobado con nc que las conexiones a los cuatro servicios permitidos funcionan.

![R4_T8_06_servicios_ok.png](../evidencias/R4_T8_06_servicios_ok.png)

Finalmente, para ver el log desde el host he activado [net.netfilter.nf](http://net.netfilter.nf)_log_all_netns y he intentado conectarme por SSH al puerto 22. La conexión ha sido rechazada con "Connection refused" y en dmesg aparecen las dos líneas del mensaje con la IP de origen 172.17.0.1 y el puerto de destino 22. También se ve el intento que había hecho antes el propio nmap.

![R4_T8_07_puerto22_log.png](../evidencias/R4_T8_07_puerto22_log.png)

Para proteger el servidor web frente a ataques de fuerza bruta o de denegación de servicio, he instalado el módulo mod_evasive de Apache. Antes de instalarlo, he lanzado desde el host la herramienta ab, del paquete apache2-utils, con el comando `ab -n 200 -c 20 http://172.17.0.2/`. El parámetro -n indica el número total de peticiones (200) y -c las que se hacen a la vez (20). Las 200 peticiones se han completado sin ningún fallo.

![R4_T9_01_ab_antes.png](../evidencias/R4_T9_01_ab_antes.png)

Después he instalado en holonet el paquete libapache2-mod-evasive.

![R4_T9_02_instalacion.png](../evidencias/R4_T9_02_instalacion.png)

He creado la carpeta /var/log/mod_evasive, propiedad de www-data, y he configurado el módulo en /etc/apache2/mods-available/evasive.conf. Con DOSPageCount y DOSPageInterval he limitado a 5 las peticiones a una misma página en 1 segundo, y con DOSSiteCount y DOSSiteInterval a 50 las peticiones a todo el sitio en 1 segundo. DOSBlockingPeriod deja bloqueada la IP durante 10 segundos, DOSHashTableSize es el tamaño de la tabla donde se guardan las IP y DOSLogDir la carpeta donde se registran los bloqueos.

![R4_T9_03_configuracion.png](../evidencias/R4_T9_03_configuracion.png)

El módulo ya había quedado activado al instalarlo. He reiniciado Apache y con `apache2ctl -M` he comprobado que aparece evasive20_module.

![R4_T9_04_modulo.png](../evidencias/R4_T9_04_modulo.png)

Al repetir la misma prueba con ab, 170 de las 200 peticiones han recibido una respuesta distinta de 2xx. ab también las cuenta como fallidas por longitud, porque la página de error no mide lo mismo que la página original.

![R4_T9_05_ab_despues.png](../evidencias/R4_T9_05_ab_despues.png)

En los registros se confirma el bloqueo. En access.log las peticiones de ApacheBench desde 172.17.0.1 aparecen con código 403, en syslog mod_evasive indica que ha puesto esa IP en la lista negra por un posible ataque DoS y en /var/log/mod_evasive se ha creado el fichero dos-172.17.0.1. También aparece un bloqueo anterior de 172.17.0.2, la IP de la propia holonet.

![R4_T9_06_logs.png](../evidencias/R4_T9_06_logs.png)

Por último, en el registro de errores de Apache (/var/log/apache2/error.log) aparecen las peticiones rechazadas por el módulo evasive20 desde 172.17.0.1, con el mensaje "client denied by server configuration: /var/www/html/".

![R4_T9_07_error_log.png](../evidencias/R4_T9_07_error_log.png)

Para detectar posibles ataques he instalado en holonet el sistema de detección de intrusos Suricata, en su versión 6.0.4.

![R4_T10_01_instalacion.png](../evidencias/R4_T10_01_instalacion.png)

He creado el fichero /etc/suricata/rules/custom-atorresans.rules y lo he añadido a la lista rule-files de suricata.yaml. En él he escrito una regla alert para el tráfico TCP que va desde el host (172.17.0.1) hacia holonet (172.17.0.2). La opción flags:S hace que solo se fije en los paquetes SYN, que son los que envía Nmap al escanear, y con threshold la alerta salta cada vez que se acumulan 20 de esos paquetes desde la misma IP en 10 segundos.

![R4_T10_02_regla_yaml.png](../evidencias/R4_T10_02_regla_yaml.png)

He comprobado la configuración y he arrancado Suricata en segundo plano sobre la interfaz eth0, con la opción -k none para que no descarte paquetes por el checksum. Al comprobar la configuración aparece un aviso porque el fichero suricata.rules no existe, pero no afecta a mi regla.

![R4_T10_03_arranque.png](../evidencias/R4_T10_03_arranque.png)

Después he lanzado desde el host un escaneo con `sudo nmap -sS 172.17.0.2`.

![R4_T10_04_nmap.png](../evidencias/R4_T10_04_nmap.png)

En /var/log/suricata/fast.log aparecen varias alertas "Posible escaneo de puertos TCP detectado", con la IP del host como origen y distintos puertos de destino en holonet, así que la regla ha detectado el escaneo.

![R4_T10_05_alerta.png](../evidencias/R4_T10_05_alerta.png)

La segunda regla es de tipo drop y sirve para bloquear las conexiones HTTP que hace ab desde el host. La he añadido al mismo fichero: filtra el tráfico TCP de 172.17.0.1 hacia el puerto 80 de holonet y, con threshold de tipo both, a partir del paquete SYN número 20 en 10 segundos descarta los siguientes de esa ventana.

Como Suricata escuchando en eth0 solo puede avisar, para que el bloqueo funcionara lo he arrancado en modo IPS con la opción -q 0. Para ello he añadido dos reglas en iptables que envían a la cola NFQUEUE el tráfico del puerto 80 entre el host y holonet, en los dos sentidos. La instancia de la prueba anterior siguió en marcha porque el comando pkill no la llegó a detener. La he dejado porque sigue detectando escaneos, y el bloqueo lo hace la instancia con -q 0.

![R4_T10_06_regla_ips.png](../evidencias/R4_T10_06_regla_ips.png)

Para probarlo, desde el host he comprobado primero que una petición normal respondía con 200 OK. Después he lanzado `ab -n 100 -c 20 -s 5 http://172.17.0.2/`, donde -s 5 es el tiempo máximo de espera en segundos. La prueba se ha detenido por timeout con solo 18 de las 100 peticiones completadas.

![R4_T10_07_ab_bloqueado.png](../evidencias/R4_T10_07_ab_bloqueado.png)

En fast.log aparecen las entradas "Posible ataque Brute Force/DoS HTTP detectado" marcadas como [Drop], y los contadores de las reglas NFQUEUE muestran que el tráfico ha pasado por la cola.

![R4_T10_08_drop_log.png](../evidencias/R4_T10_08_drop_log.png)

La tercera regla es de tipo reject y está pensada para rechazar las conexiones HTTP de la herramienta gobuster. Además del origen (el host) y del destino (el puerto 80 de holonet), filtra por el User-Agent, que en gobuster contiene la palabra "gobuster", para no afectar a otras peticiones. Con threshold de tipo both actúa a partir de la petición número 10 en 10 segundos. Después de añadirla he reiniciado Suricata para que cargara las tres reglas.

![R4_T10_09_regla_reject.png](../evidencias/R4_T10_09_regla_reject.png)

En el host he instalado gobuster y he creado una lista de palabras de prueba, words.txt, con algunos nombres habituales y cien inventados.

![R4_T10_10_gobuster_config.png](../evidencias/R4_T10_10_gobuster_config.png)

He lanzado `gobuster dir -u http://172.17.0.2 -w words.txt --timeout 5s`. Las primeras peticiones han pasado, pero a partir de ahí todas han fallado por timeout.

![R4_T10_10_gobuster.png](../evidencias/R4_T10_10_gobuster.png)

En fast.log aparece la alerta "Intento de descubrimiento de directorios gobuster", con la regla 1000003, marcada como [Drop].

![R4_T10_11_reject_log.png](../evidencias/R4_T10_11_reject_log.png)

Con una regla reject esperaba que la conexión se cortara con un paquete RST y no que se quedara esperando. Pensé que el RST que envía Suricata también entraba en la cola NFQUEUE y no llegaba al host, así que he añadido en OUTPUT una regla que deja salir directamente los paquetes RST del puerto 80.

![R4_T10_12_rst_iptables.png](../evidencias/R4_T10_12_rst_iptables.png)

Al repetir la prueba ya aparecen errores "connection reset by peer", es decir, las conexiones se rechazan. Siguen saliendo algunos timeout, que atribuyo a la regla drop anterior, porque también filtra el puerto 80.

![R4_T10_13_gobuster_reset.png](../evidencias/R4_T10_13_gobuster_reset.png)

A continuación he comprobado con Nmap si el Apache de holonet tiene vulnerabilidades conocidas. Para que las protecciones que había puesto no bloquearan el escaneo, antes he quitado las reglas NFQUEUE, he parado Suricata y he desactivado mod_evasive de forma temporal.

![R4_T11_01_preparacion.png](../evidencias/R4_T11_01_preparacion.png)

Desde el host he lanzado `sudo nmap -sV --script vuln -p 80,443 172.17.0.2`, donde -sV detecta las versiones y --script vuln ejecuta los scripts de vulnerabilidades. Nmap ha identificado Apache 2.4.52 y ha listado 97 CVE distintas, además de entradas con exploits públicos. También ha encontrado la carpeta /private/, protegida con un 401.

![R4_T11_02_nmap_antes.png](../evidencias/R4_T11_02_nmap_antes.png)

Antes de actualizar he visto que ya tenía la última versión que ofrece Ubuntu (2.4.52-1ubuntu4.29). En el historial de apt aparece que había pasado de la 2.4.52-1ubuntu4.27 a esta con el apt upgrade de la primera tarea, pero Nmap seguía detectando la 2.4.52. También he visto que en su registro de cambios aparecen corregidas varias de las CVE que marcaba Nmap, como CVE-2026-106165 o CVE-2026-137827. Ubuntu aplica los parches sin cambiar el número de versión y Nmap se guía por ese número, así que parte de los resultados eran falsos positivos.

![R4_T11_03_historial_apt.png](../evidencias/R4_T11_03_historial_apt.png)

![R4_T11_04_policy.png](../evidencias/R4_T11_04_policy.png)

Para pasar a una versión más nueva he usado el repositorio de Ondřej Surý ([packages.sury.org](http://packages.sury.org)), uno de los mantenedores de Apache en Debian. Como consideraciones de seguridad, he hecho antes una copia de /etc/apache2 y /var/www, y he descargado y revisado el script que añade el repositorio antes de ejecutarlo. El repositorio queda verificado con su clave de firma.

![R4_T11_05_backup_repo.png](../evidencias/R4_T11_05_backup_repo.png)

Después he comprobado que la versión candidata era la 2.4.72, que es la última publicada.

![R4_T11_06_candidate.png](../evidencias/R4_T11_06_candidate.png)

He actualizado Apache con la opción --force-confold, para conservar los ficheros de configuración modificados, y con --no-remove, para que la instalación se cancelara si tenía que desinstalar algún paquete.

![R4_T11_07_upgrade.png](../evidencias/R4_T11_07_upgrade.png)

Tras reiniciar el servicio, la sintaxis de la configuración es correcta, la versión es la 2.4.72, la web responde por HTTP y /private/ sigue pidiendo autenticación.

![R4_T11_08_verificacion.png](../evidencias/R4_T11_08_verificacion.png)

La petición por HTTPS no ha respondido. He visto en el primer escaneo que el puerto 443 ya servía HTTP sin cifrar antes de actualizar, así que no se debe a la actualización.

![R4_T11_08_1_puerto443.png](../evidencias/R4_T11_08_1_puerto443.png)

Por último, he repetido el mismo escaneo. Nmap detecta ahora Apache 2.4.72 y ya no aparece ninguna CVE. Solo queda una entrada, GHSA-XM48-VPF9-PGMX, con puntuación 0.0, y /private/ sigue respondiendo con 401.

![R4_T11_09_nmap_despues.png](../evidencias/R4_T11_09_nmap_despues.png)

Después he querido que el servidor web dejara de anunciar su versión. Desde el host he lanzado `nmap -sV -p 80,443 172.17.0.2` y en los dos puertos aparecía Apache 2.4.72, además del sistema Ubuntu en el puerto 80. Esta información le sirve a un atacante en la fase de vigilancia para buscar vulnerabilidades concretas de esa versión.

![R4_T12_01_nmap_antes.png](../evidencias/R4_T12_01_nmap_antes.png)

Para ocultarla, he guardado una copia de /etc/apache2/conf-available/security.conf y he cambiado dos directivas. Con `ServerTokens Prod` la cabecera Server solo indica que es Apache, sin versión ni sistema operativo, y con `ServerSignature Off` se quita la firma que Apache añade en las páginas que genera, como las de error. He revisado la sintaxis con `apache2ctl configtest` y he reiniciado el servicio.

![R4_T12_02_config.png](../evidencias/R4_T12_02_config.png)

Al repetir el mismo escaneo, los dos puertos aparecen solo como "Apache httpd", sin número de versión ni referencia a Ubuntu. Tampoco aparece ya la línea Service Info que mostraba el nombre del equipo. El servidor sigue respondiendo, pero ya no da esos datos.

![R4_T12_03_nmap_despues.png](../evidencias/R4_T12_03_nmap_despues.png)

Para poder analizar el tráfico de red ante una intrusión, he instalado en holonet la herramienta de captura tcpdump.

![R4_T13_01_instalacion.png](../evidencias/R4_T13_01_instalacion.png)

Después la he dejado escuchando con `tcpdump -i eth0 -Z root -w ssh_capture.pcap port 4004`. Con -i indico la interfaz, con -w guardo el tráfico en formato PCAP y con port 4004 capturo solo el puerto de mi servidor SSH. La opción -Z root hace que tcpdump no cambie de usuario y pueda escribir el fichero en /root. Con la captura en marcha, desde el host me he conectado por SSH con el usuario pilot y mi clave, y he cerrado la sesión con `exit`.

![R4_T13_02_conexion_ssh.png](../evidencias/R4_T13_02_conexion_ssh.png)

Al detener tcpdump con Ctrl+C, ha indicado que había capturado 63 paquetes y que el kernel no había descartado ninguno.

![R4_T13_03_captura.png](../evidencias/R4_T13_03_captura.png)

Para analizarla, he obtenido el identificador del contenedor y he copiado el fichero al host con `docker cp`. Además, he cambiado el propietario a mi usuario para poder abrirlo.

![R4_T13_04_copia_docker.png](../evidencias/R4_T13_04_copia_docker.png)

Por último, he abierto el fichero con Wireshark y he usado el filtro `ip.src == 172.17.0.1 && ip.dst == 172.17.0.2`, para ver solo las tramas que van del host a holonet. La primera es la número 1, un paquete SYN que inicia la conexión TCP. Su puerto de origen es el 46122, elegido por el host, y el de destino es el 4004, donde escucha el servidor SSH.

![R4_T13_05_wireshark.png](../evidencias/R4_T13_05_wireshark.png)

Como mejora adicional he instalado ModSecurity, un cortafuegos de aplicaciones web (WAF) para Apache, con el conjunto de reglas de OWASP (OWASP CRS). Lo he elegido porque las protecciones anteriores no revisan si el contenido de una petición web es un ataque: iptables filtra por direcciones y puertos, mod_evasive cuenta peticiones y mis reglas de Suricata se fijan en el número de conexiones y en el User-Agent. ModSecurity analiza la petición HTTP en el nivel de aplicación y puede bloquear intentos de inyección SQL, XSS o acceso a ficheros del sistema antes de que lleguen a la web.

Antes de instalarlo, he preparado en el host un script que lanza con curl cuatro peticiones: una normal, una inyección SQL, un XSS y un path traversal. La página de holonet no es vulnerable a estos ataques, así que la prueba sirve para ver si el servidor los frena. En ese momento las cuatro respondían con un 200.

![R4_T14_01_antes.png](../evidencias/R4_T14_01_antes.png)

Después he instalado en holonet los paquetes libapache2-mod-security2 y modsecurity-crs.

![R4_T14_02_instalacion.png](../evidencias/R4_T14_02_instalacion.png)

He partido de la configuración recomendada y he cambiado `SecRuleEngine` de DetectionOnly a On, porque con el primer valor solo registra los ataques y no los bloquea. También he comprobado que la configuración del módulo carga las reglas de OWASP, he reiniciado Apache y he verificado que security2_module está activo.

![R4_T14_03_config.png](../evidencias/R4_T14_03_config.png)

Al repetir las mismas pruebas, la petición normal sigue respondiendo con un 200 y los tres ataques reciben un 403.

![R4_T14_04_despues.png](../evidencias/R4_T14_04_despues.png)

En el registro de errores de Apache se ve qué reglas han saltado, por ejemplo la 942100 para la inyección SQL, la 941100 para el XSS y la 930110 para el path traversal. Cada regla suma puntos y, cuando el total de una petición supera el umbral, se bloquea: las puntuaciones han sido 8 para la inyección SQL, 18 para el XSS y 43 para el path traversal. También aparece en las cuatro peticiones la regla 920350, porque accedo al servidor por su dirección IP, pero por sí sola no llega a bloquear, como se ve en la petición normal.

![R4_T14_05_logs.png](../evidencias/R4_T14_05_logs.png)
