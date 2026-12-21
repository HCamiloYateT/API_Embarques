# Servicio Linux para una consultora

La aplicación externa:app consulta la vista SQL directamente en cada página. Solo devuelve los alias autorizados en el servidor. Incluye todas las filas permitidas por la vista dentro de las fechas solicitadas. No usa los accesos por cliente del piloto. No publicar api:app ni RStudio.

## Contrato para la consultora

Solicitar un token mediante OAuth 2.0 Client Credentials al proveedor acordado por un canal seguro. Usar exclusivamente HTTPS y enviar el token en la cabecera Authorization con esquema Bearer. Ejemplo ficticio

    GET /v1/embarques?desde=2025-01-01&hasta=2025-01-31&pagina=1&limite=200
    Authorization: Bearer <token>

Las fechas de creación son inclusivas, con máximo 31 días por intervalo. pagina comienza en 1, limite admite de 1 a 200 y por defecto vale 100. Leer datos y aumentar pagina sin cambiar limite hasta que hay_mas sea falso. Para históricos grandes dividir por días. Los cambios concurrentes pueden desplazar registros entre páginas. Conciliar nuevamente los intervalos modificados. Una fecha de creación no identifica la última actualización.

Ante 401 renovar el token una vez. Ante 403 revisar permisos y ante 422 revisar parámetros. Para 429 o 503 reintentar con espera exponencial y un máximo de tres intentos. Nunca registrar el token ni las respuestas comerciales.

## Instalación por el administrador

1. Usar una cuenta Linux de servicio embarques sin inicio de sesión y grupo exclusivo embarques. Usar el intérprete compartido /usr/local/bin/python3.10 y sus paquetes globales. Verificar unixODBC, Microsoft ODBC Driver 18 y la CA de SQL. Mantener el código en /opt/embarques propiedad de root. Verificar que el usuario del servicio tenga acceso de lectura y que únicamente administradores puedan modificar el intérprete y sus paquetes. Desde el proyecto, ejecutar con la cuenta del servicio

       /usr/local/bin/python3.10 -s -m pip check
       /usr/local/bin/python3.10 -s -m pip install --dry-run --no-cache-dir --only-binary=:all: -r requirements.txt
       /usr/local/bin/python3.10 -s -c 'import pyodbc; print(pyodbc.drivers())'
       /usr/local/bin/python3.10 -s -m unittest -v

   La simulación puede descargar metadatos. Si propone cambios, revisar el impacto en las demás aplicaciones antes de instalar. La opción -s excluye los paquetes personales. Para RStudio, API_PYTHON permite elegir el ejecutable. Mantener el Python del sistema y el de JupyterHub intactos.
2. Instalar la vista privada con el DBA y validar unicidad del orden, tipos, carga y conteos contra el origen. La vista de ejemplo del piloto tiene menos columnas. Conceder al usuario SQL solo SELECT sobre la vista y permitir tráfico SQL únicamente desde el servidor autorizado.
3. Registrar una aplicación confidencial exclusiva para Client Credentials. Restringir el permiso embarques.read.all a esa identidad de máquina. Emitir JWT RS256 con iss HTTPS, aud como cadena, client_id, scope separado por espacios, iat y exp enteros, vigencia máxima de 900 segundos. Verificar que el proveedor emita estos campos. Obtener por canal autenticado la clave pública RSA PEM del emisor, mínimo 2048 bits. La rotación requiere sustituirla y reiniciar el servicio. Para revocar de inmediato detener el servicio y deshabilitar el cliente en el emisor. Los tokens existentes pueden seguir válidos hasta exp si el servicio continúa activo.
4. Crear /etc/embarques/servicio.env de root con modo 0600, una variable por línea. Incluir TOTAL_CAMPOS_API con el número aprobado de columnas y CAMPOS_API entre comillas, FECHA_MINIMA, SQL_AUTH=sys, SQL_DATABASE, SQL_SERVER, SYS_UID, SYS_PWD, JWT_ISSUER, JWT_AUDIENCE, JWT_CLIENT_ID y JWT_PUBLIC_KEY con la ruta absoluta al PEM público legible por el servicio. Systemd no carga .Renviron. Aprovisionar los secretos desde el gestor corporativo. No copiar la clave privada del emisor. No guardar archivos de entorno en el repositorio.
5. Copiar embarques.service en /etc/systemd/system. Dar al trabajador Nginx acceso al grupo embarques para el socket y reiniciar Nginx tras cambiar grupos. Ejecutar systemctl daemon-reload y systemctl enable --now embarques.service. El inicio comprueba SELECT TOP (0). Revisar journalctl -u embarques.service y proteger los registros de auditoría.
6. Adaptar nginx.example.conf con dominio y certificado válidos. Validar con nginx -t. En pruebas privadas verificar 401 sin token, 403 con otro cliente, 200 con dos clientes en los datos y 429 al superar la cuota. Revisar latencia y plan SQL antes de abrir solo HTTPS 443. El límite inicial global es 60 peticiones por minuto y 4 simultáneas. Si la consultora confirma IPs fijas añadir allow y deny all en la ubicación. Mantener la autenticación en todos los casos.

## Cambios en la lista de campos

Instalar la vista privada y su lista explícita de alias como una misma versión. TOTAL_CAMPOS_API conserva el valor 40 si se omite para instalaciones anteriores. El servicio comprueba el total y rechaza los alias internos de ordenación. El recuento no sustituye la revisión de los nombres y del contenido por el administrador. El consumidor no puede pedir columnas adicionales.

La vista debe resolver los códigos de catálogo dentro de SQL. Cuando falte una equivalencia se devuelve null. Revisar los valores pendientes antes de entregar datos. Validar también campos de texto libre y datos financieros. Al retirar o renombrar claves JSON coordinar el cambio con el consumidor antes de reiniciar el servicio.

## Lectura bajo demanda con R

Para externa:app se puede seleccionar LECTOR_API=r. El valor predeterminado odbc conserva el comportamiento con vista. El piloto api:app sigue usando ODBC. En modo R no se requiere crear objetos en SQL Server. Python mantiene la autenticación, las fechas, la paginación, la auditoría y el control de columnas. Conservar pyodbc instalado por los módulos compartidos.

Agregar al archivo privado del servicio LECTOR_API=r, R_SCRIPT_BIN con la ruta absoluta de Rscript, R_DB_ALIAS con el alias admitido por racafeBD y R_SQL_FILE con la ruta absoluta de la plantilla privada. Mantener SQL_AUTH=sys, SYS_UID, SYS_PWD, las variables de columnas, fecha mínima y JWT. En este modo el alias y la librería determinan el destino SQL. SQL_SERVER y SQL_DATABASE del conector Python no lo modifican. Rscript --vanilla hereda las variables del servicio y no lee el .Renviron personal. Usar bibliotecas de R accesibles al servicio con ProtectHome=true y configurar R_LIBS_SITE si hace falta. Proteger la plantilla y el código contra escritura por el servicio. Nunca subir el paquete privado al repositorio.

La plantilla de solo lectura para SQL Server 2016 o posterior debe devolver una fila con columna payload, JSON de la página en UTF-16LE hexadecimal, con FOR JSON PATH, INCLUDE_NULL_VALUES. Así se conservan posiciones, separadores y nulos. Las únicas sustituciones son {desde} y {fin} en formato AAAAMMDD (fin exclusivo), {salto} y {cantidad} enteros. Ordenar por una clave única. El arranque consulta la fecha mínima y comprueba las columnas si hay filas. Validar también un periodo con datos.

Cada solicitud autorizada ejecuta un proceso R independiente. Límite de dos simultáneos por trabajador y 30 segundos por ejecución. Un fallo devuelve 503 sin consultar otro origen. Medir el arranque de R, memoria, tamaño de respuesta y carga SQL antes de habilitar tráfico. No ejecutar RStudio como servidor HTTP.

Para pruebas internas confirmar el destino del alias. Antes de permitir acceso externo verificar autenticación del servidor SQL en la implementación de racafeBD. Si usa TrustServerCertificate=yes, corregir el conector para validar el certificado y su nombre o mantener la conexión ODBC de Python con validación estricta. HTTPS del proxy protege otro tramo.
