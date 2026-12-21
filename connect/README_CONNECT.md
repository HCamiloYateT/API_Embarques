# API de embarques con Plumber y Posit Connect

Esta variante publica la API directamente desde RStudio/Posit Connect. Usa
`racafeBD::ConsultaSistema` mediante `lectura.R` y conserva la consulta privada
en `pagina.local.sql`. Python no participa en el despliegue.

## Configuración

Configura únicamente estos secretos en las variables del contenido de Connect.

- `SYS_UID` y `SYS_PWD` son las credenciales de SQL que utiliza `racafeBD`.
- `EMBARQUES_API_KEY` es la clave del encabezado `X-API-Key`.

`lectura.R` usa el alias `syscafe` y lee `/etc/embarques/privado/pagina.local.sql`.
Comprueba que el usuario de ejecución de Connect tenga acceso de lectura a ese
archivo. Mantenlo fuera del paquete de publicación y del repositorio.

`plumber.R` fija la fecha mínima en 2024-11-23, la zona horaria en
`America/Bogota` y tanto `LANG` como `LC_ALL` en `C.UTF-8`.

## Publicación

1. Crear contenido de tipo API en Posit Connect.
2. Subir `plumber.R`, `lectura.R` y las dependencias R.
3. Configurar las variables privadas del contenido.
4. Probar primero con acceso restringido.
5. Entregar a la consultora el encabezado `X-API-Key` por un canal seguro.

La URL final depende de la configuración de Connect. La ruta de la aplicación
es `/v1/embarques`. Para exponerla como
`https://analitica.racafe.com/api/embarques/v1/embarques`, Connect o Nginx debe
asignar ese prefijo a la aplicación publicada.

## Ejemplo

```bash
curl -H 'X-API-Key: CLAVE_PRIVADA' \
  'https://analitica.racafe.com/api/embarques/v1/embarques?desde=2025-01-01&hasta=2025-01-31&pagina=1&limite=100'
```

El rango máximo es de 31 días y la respuesta incluye 85 campos por registro.
