# API de embarques con FastAPI y R

Uvicorn sirve [api.py](api.py). Cada solicitud autorizada ejecuta
[consulta.R](consulta.R), que reutiliza [leer_pagina](connect/lectura.R)
y racafeBD::ConsultaSistema. Se conserva Plumber como respaldo en connect/.
FastAPI funciona sin Posit Connect.

## Instalación en Linux

Usa un servidor con acceso a syscafe. Instala Python 3.12, Rscript,
racafeBD y los controladores de la conexión. Comprueba con el usuario del
servicio que R puede cargar el paquete sin perfiles de inicio.

```bash
Rscript --vanilla -e 'stopifnot(requireNamespace("racafeBD", quietly=TRUE))'
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Mantén /etc/embarques/privado/pagina.local.sql fuera del repositorio con
lectura para el servicio. Debe contener {desde}, {fin}, {salto} y {cantidad}
y retornar una fila con la columna payload en hexadecimal UTF-16LE.
Verifica que el SQL excluya la fecha fin y devuelva solo campos autorizados.
Python entrega al cliente todos los campos del resultado.

Configura SYS_UID y SYS_PWD para racafeBD y EMBARQUES_API_KEY para la API
en el entorno del servicio. Genera una clave exclusiva con openssl rand -hex 32.
R_SCRIPT_BIN permite especificar la ruta absoluta a Rscript.
Desde la raíz del proyecto, para una prueba local ejecuta

```bash
.venv/bin/uvicorn api:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000/docs y usa Authorize. La prueba debe devolver
200 con una consulta conocida. Un 503 indica fallo del lector, espera superior
a 30 segundos o dos consultas simultáneas en curso por proceso.
Para las pruebas aisladas instala httpx y ejecuta .venv/bin/python -m unittest.

## Acceso del consultor

En producción ejecuta el comando con un supervisor como systemd, un usuario
sin privilegios y un archivo de entorno privado. En el servidor HTTPS de
Nginx agrega esta ubicación exacta si está disponible. Así puedes mantener
Connect en las demás rutas y dejar Swagger solo en el servidor local.

```nginx
location = /api/embarques/v1/embarques {
    proxy_pass http://127.0.0.1:8000/v1/embarques;
    proxy_read_timeout 40s;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Comprueba nginx -t antes de recargar. Prueba desde la red autorizada del
consultor con y sin clave (200 y 401). Entrega la [guía](CONSULTOR.md)
con el dominio confirmado y la clave por un canal seguro separado.
