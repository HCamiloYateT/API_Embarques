## Prueba real en RStudio

Con racafeBD y jsonlite instalados y SYS_UID y SYS_PWD disponibles, suba el paquete autorizado privado.zip a la raíz del proyecto. RStudio puede extraer automáticamente la carpeta privado/. Ejecute desde la raíz en la red interna

```r
source("probar_real.R", encoding = "UTF-8")
```

El script acepta el ZIP o la carpeta extraída. Valida los nombres de los 85 campos y ejecuta la prueba de lectura de enero de 2025. No reemplaza una carpeta existente ni instala paquetes. La carpeta debe contener pagina.local.sql, campos_consultora.csv, campos.env y alias.txt. Mantenga el ZIP y los archivos privados fuera de Git y restringidos a la cuenta autorizada. Para probar sin conexión use probar.R con PRUEBA_R_DIR sin definir.

Para integración externa en Linux consultar [la guía de la consultora](LINUX.md). El flujo local de este documento usa credenciales y permisos distintos.

# Piloto local del cuadro de embarques

Python 3.10 o posterior y Microsoft ODBC Driver 18 for SQL Server. Lee directamente SQL Server, sin ejecutar el ETL ni sus transformaciones. Las fechas filtran creación de PO, no zarpe. Los filtros comerciales se definen en la vista privada.

1. Con el DBA, instalar la vista privada en pruebas siguiendo el contrato de vista.example.sql. Dar solo SELECT sobre esa vista a la identidad del servicio. Verificar que el orden sea único por cliente y comparar conteos contra el origen.
2. En la carpeta del proyecto, con un entorno virtual activo, ejecutar en PowerShell

       python -m pip install -r requirements.txt
       python -m unittest
       $env:SQL_ODBC='Driver={ODBC Driver 18 for SQL Server};Server=SERVIDOR_INTERNO;Database=BASE_INTERNA;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=no;'

   Configurar también CAMPOS_API (alias autorizados separados por espacios) y FECHA_MINIMA (AAAA-MM-DD) mediante el archivo privado config.local.ps1 ejecutando `. .\config.local.ps1` en PowerShell. Sustituir el servidor por el nombre cubierto por el certificado. Usar la identidad Windows dedicada.
3. Generar una clave aleatoria en una consola privada por consumidor. Sustituir 123 por el NIT autorizado y demo por un alias sin datos personales.

       python -c "import secrets,hashlib,json; t=secrets.token_hex(32); print(t); print(json.dumps({hashlib.sha256(t.encode()).hexdigest():dict(nit='123',alias='demo')}))"

   Guardar la primera línea en el gestor de secretos del cliente como EMBARQUES_TOKEN. Copiar solo la segunda línea como valor de ACCESOS en el proceso servidor. Ejemplo de sintaxis en PowerShell

       $env:ACCESOS='{"REEMPLAZAR_POR_HASH":{"nit":"123","alias":"demo"}}'
       python verificar.py
       python -m uvicorn api:app --host 127.0.0.1 --no-access-log

   No guardar claves en código, historial ni repositorios. Para revocar, eliminar la entrada y reiniciar. Las claves del piloto no caducan automáticamente.
4. En RStudio local con EMBARQUES_TOKEN disponible, instalar httr2 y ejecutar cliente.R. Ajustar fechas y aumentar pagina mientras hay_mas sea verdadero. Máximo 31 días inclusivos, 200 filas por página y 1000 páginas. Dividir periodos grandes. Cambios concurrentes pueden desplazar filas entre páginas. Para exportaciones reproducibles usar un corte estable.

## Antes de compartir
Validar destinatarios y reducir campos según necesidad, especialmente factura, NIT, reserva y lotes. Para terceros exigir aislamiento adicional en SQL por identidad, autenticación de corta duración con permisos por consumidor, HTTPS, red restringida, límites de solicitudes, auditoría central y pruebas de separación entre clientes. Mantener SQL privado. Medir carga y evaluar una réplica si afecta producción. El piloto no implementa estos controles de despliegue.

## Alternativa con credenciales del entorno de R

En el servidor, para usar autenticación SQL en lugar de la cadena SQL_ODBC, definir SQL_AUTH=sys. Este modo ignora SQL_ODBC y requiere las siguientes variables.

- SYS_UID y SYS_PWD contienen las credenciales de una cuenta dedicada con solo lectura sobre la vista. Evitar cuentas personales o con acceso general.
- SQL_SERVER contiene el nombre que figura en el certificado y opcionalmente el puerto separado por coma.
- SQL_DATABASE contiene el nombre real de la base.

Mantener CAMPOS_API, FECHA_MINIMA y ACCESOS del piloto en el mismo entorno. Instalar la CA de confianza del servidor SQL. No desactivar la validación del certificado.

Python no carga .Renviron automáticamente. Si las variables están disponibles en RStudio, abrir una sesión dedicada en la carpeta del proyecto y ejecutar `source("iniciar.R")`. El script selecciona el modo sys y ejecuta Python en primer plano con el entorno heredado. API_PYTHON puede indicar la ruta del ejecutable compartido. Un archivo PowerShell ejecutado en otra consola no cambia las variables de una sesión R ya abierta.

Para arrancar desde PowerShell con las variables disponibles en esa consola, ejecutar `$env:SQL_AUTH="sys"` y el comando uvicorn del paso 3. Proteger los archivos locales con permisos de la cuenta de servicio. No imprimir el entorno ni incluir secretos en argumentos. El consumidor usa únicamente EMBARQUES_TOKEN desde otra sesión, sin credenciales SQL.

## Verificación del piloto

Desde la raíz del proyecto, ejecutar `python -m unittest -v` con las dependencias instaladas. Las pruebas usan conexiones simuladas y datos ficticios.

Para validar el entorno del servidor, cargar las variables del modo elegido y ejecutar `python verificar.py`. Usar alias de 1 a 64 letras ASCII, dígitos, puntos, guiones o guiones bajos. La verificación comprueba la estructura de ACCESOS y ejecuta una consulta TOP (0) con las columnas configuradas, filtros y orden de la API. Si termina con error, corregir el problema antes de iniciar. El arranque con iniciar.R incluye esta comprobación.

Para una prueba funcional, usar una base de pruebas aislada con vista.example.sql, CAMPOS_API igual a `Pedido Sacos`, FECHA_MINIMA igual a `2025-01-01` y una clave de prueba para el cliente 123. Iniciar el servidor y ejecutar cliente.R en otra sesión con httr2 y EMBARQUES_TOKEN. Debe devolver DEMO y 10 sacos. Repetir con otra clave asignada al cliente 456 y comprobar que la respuesta esté vacía. Descartar ambas claves al finalizar.

La verificación sin filas no comprueba el contenido, la separación real de datos ni el rendimiento. Validar esos puntos en la red interna antes de autorizar consumidores.

## Pruebas desde RStudio

Desde la raíz del repositorio, con jsonlite instalado, ejecutar la prueba simulada sin credenciales ni acceso a SQL. Valida la plantilla, los 85 campos, los nulos, las tildes y los separadores por lote. También comprueba el rechazo de columnas inesperadas y parámetros inválidos.

```r
Sys.unsetenv("PRUEBA_R_DIR")
source("probar.R", encoding = "UTF-8")
```

Para la prueba de integración, descomprimir el paquete privado fuera del repositorio. Configurar R_DB_ALIAS en la sesión con el alias aprobado de racafeBD y comprobar que SYS_UID y SYS_PWD estén disponibles. PRUEBA_R_DIR debe apuntar a la carpeta que contiene pagina.local.sql y campos_consultora.csv. Usar únicamente la plantilla privada revisada. Ejecutar en la red interna con permisos de lectura.

```r
Sys.setenv(PRUEBA_R_DIR = "/ruta/al/paquete/privado")
source("probar.R", encoding = "UTF-8")
Sys.unsetenv("PRUEBA_R_DIR")
```

Con PRUEBA_R_DIR definida se realiza una consulta real de hasta diez filas de enero de 2025 y se comparan los nombres de las columnas con el diccionario. La prueba muestra solo conteos. Esta prueba cubre el lector de R. Para comprobar la API HTTP y sus permisos se requieren las pruebas Python y la configuración de LINUX.md.
