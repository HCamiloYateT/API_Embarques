# Consulta de embarques


Guarda la clave recibida en la variable de entorno EMBARQUES_API_KEY.

```bash
curl --fail-with-body -H "X-API-Key: $EMBARQUES_API_KEY" \
  'https://analitica.racafe.com/api/embarques/v1/embarques?desde=2025-01-01&hasta=2025-02-01'
```

El ejemplo solicita enero completo. Usa fechas YYYY-MM-DD con inicio incluido
y fin excluido. Ambas fechas son obligatorias. Puedes consultar cualquier
intervalo disponible sin fecha mínima de negocio ni duración máxima.

Al omitir limite recibes todos los registros del intervalo en una respuesta
JSON con limite nulo. Para paginar, indica un limite entero positivo sin
máximo fijo y empieza en pagina 1. Para descargas grandes conviene paginar.
Si la transferencia se interrumpe, descarta el JSON incompleto y reintenta
con páginas más pequeñas.

Lee los registros en datos. El campo total cuenta únicamente los registros
de esa página. Si hay_mas es true, incrementa pagina y conserva las fechas
y el límite. Termina cuando hay_mas sea false.

Ante un 401 verifica la clave. Ante un 422 revisa fechas y paginación.
Si recibes 503 espera unos segundos antes de reintentar.
