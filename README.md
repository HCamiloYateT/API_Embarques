# Piloto local del cuadro de embarques

Python 3.12 y Microsoft ODBC Driver 18 for SQL Server. Lee directamente SQL Server, sin ejecutar el ETL ni sus transformaciones. Las fechas filtran creación de PO, no zarpe. Los filtros comerciales se definen en la vista privada.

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
       python -m uvicorn api:app --host 127.0.0.1 --no-access-log

   No guardar claves en código, historial ni repositorios. Para revocar, eliminar la entrada y reiniciar. Las claves del piloto no caducan automáticamente.
4. En RStudio local con EMBARQUES_TOKEN disponible, instalar httr2 y ejecutar cliente.R. Ajustar fechas y aumentar pagina mientras hay_mas sea verdadero. Máximo 31 días inclusivos, 200 filas por página y 1000 páginas. Dividir periodos grandes. Cambios concurrentes pueden desplazar filas entre páginas. Para exportaciones reproducibles usar un corte estable.

## Antes de compartir
Validar destinatarios y reducir campos según necesidad, especialmente factura, NIT, reserva y lotes. Para terceros exigir aislamiento adicional en SQL por identidad, autenticación de corta duración con permisos por consumidor, HTTPS, red restringida, límites de solicitudes, auditoría central y pruebas de separación entre clientes. Mantener SQL privado. Medir carga y evaluar una réplica si afecta producción. El piloto no implementa estos controles de despliegue.
