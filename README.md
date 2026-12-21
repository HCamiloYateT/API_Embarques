# API de embarques con FastAPI y R

Uvicorn sirve [api.py](api.py). Cada solicitud autorizada ejecuta
[consulta.R](R/consulta.R), que reutiliza [leer_pagina](R/lectura.R)
y racafeBD::ConsultaSistema.
FastAPI funciona sin Posit Connect.

## Ejecución en OEAPP

Para el arranque permanente sigue la [guía de systemd](deploy/systemd.md).

Usa el Python 3.10 global del servidor, como DocumentosTerceros.
requirements.txt documenta las dependencias. Evita instalar paquetes o
crear un entorno virtual en OEAPP. Desde la raíz de API_Embarques verifica
el entorno del usuario del servicio y comprueba que el puerto propuesto
8020 esté libre. El portal usa 8019.

```bash
/usr/local/bin/python3.10 -c "import fastapi, uvicorn; print(fastapi.__version__, uvicorn.__version__)"
Rscript --vanilla -e 'stopifnot(requireNamespace("racafeBD", quietly=TRUE))'
ss -ltn 'sport = :8020'
```

Mantén `privado/pagina.local.sql` en la raíz del proyecto, excluido de Git y con
lectura para el servicio. Debe contener {desde}, {fin}, {salto} y {cantidad}
y retornar una fila con la columna payload en hexadecimal UTF-16LE.
Verifica que el SQL excluya la fecha fin y devuelva solo campos autorizados.
Python entrega al cliente todos los campos del resultado.

Configura SYS_UID y SYS_PWD para racafeBD y EMBARQUES_API_KEY para la API
en el entorno del servicio. Genera una clave exclusiva con openssl rand -hex 32.
R_SCRIPT_BIN permite especificar la ruta absoluta a Rscript.
Uvicorn debe heredar las tres variables exportadas en la terminal o el servicio.
Rscript se ejecuta con --vanilla y no carga .Renviron. La clave de la API
solo se usa en Python. La carpeta de trabajo del lector es la de api.py.
Desde la raíz del proyecto, para una prueba local ejecuta

```bash
/usr/local/bin/python3.10 -m uvicorn api:app --host 127.0.0.1 --port 8020
```

Desde otra terminal comprueba el proceso con
`curl -fsS http://127.0.0.1:8020/health`. Esta ruta no consulta SQL.
Para validar la conexión usa el ejemplo de la guía del consultor con
`http://127.0.0.1:8020/v1/embarques` como URL local. La prueba debe devolver
200 con una consulta conocida. Un 503 indica fallo del lector, espera superior
a 30 segundos o dos consultas simultáneas en curso por proceso.
En desarrollo, con httpx disponible, ejecuta python -m unittest discover -s tests.

## Acceso del consultor

Incluye [el bloque de Nginx](deploy/nginx-embarques.conf) dentro del
servidor HTTPS de analitica.racafe.com tras confirmar la ruta y el puerto.
Si cambias el puerto, actualiza también el comando de Uvicorn.
Solo se reenvía la ruta exacta de embarques. Swagger y la comprobación de
salud quedan locales.

Comprueba nginx -t antes de recargar. Prueba desde la red autorizada del
consultor con y sin clave (200 y 401). Entrega la [guía](docs/CONSULTOR.md)
con el dominio confirmado y la clave por un canal seguro separado.

## Consultas históricas

Sin limite, la API transmite todos los registros del intervalo en un JSON.
Los clientes que antes dependían de las primeras 100 filas deben enviar
`limite=100`. Las páginas posteriores requieren un límite explícito.
R consulta por lotes de hasta 1.000 registros con una fila adicional para detectar si hay más.
El tiempo de espera de 30 segundos se aplica por llamada a R.
Si un lote posterior falla tras iniciar la respuesta, el JSON queda incompleto.

Antes de desplegar comprueba que la plantilla privada permite fechas históricas,
devuelve solo campos autorizados y ordena por una combinación única y estable.
Cada lote es una consulta independiente. Las modificaciones concurrentes
pueden cambiar los resultados entre lecturas.
