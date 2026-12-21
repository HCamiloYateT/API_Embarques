# API de embarques con Plumber y Posit Connect

Esta variante publica la API directamente desde RStudio/Posit Connect. Usa
`racafeBD::ConsultaSistema` mediante `lectura.R` y conserva la consulta privada
en `pagina.local.sql`. Python no participa en el despliegue.

## Archivos privados

Configurar en Posit Connect, fuera del repositorio:

- `R_SQL_FILE`, ruta privada a `pagina.local.sql`
- `R_DB_ALIAS=syscafe`
- `R_LIBS_SITE=/opt/R/library/4.5`
- `FECHA_MINIMA=2024-11-23`
- `EMBARQUES_API_KEY`, clave para el encabezado `X-API-Key`
- `LANG=C.UTF-8`
- `LC_ALL=C.UTF-8`
- `TZ=America/Bogota`

Las credenciales que `racafeBD` necesita deben estar configuradas en el
entorno seguro de Posit Connect o mediante el mecanismo institucional de
RStudio. Nunca deben entrar al repositorio.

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
