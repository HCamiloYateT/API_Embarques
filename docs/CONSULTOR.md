# Consulta de embarques

Reemplaza el dominio de ejemplo por el confirmado por el administrador.
Guarda la clave recibida en la variable de entorno EMBARQUES_API_KEY.

```bash
curl --fail-with-body -H "X-API-Key: $EMBARQUES_API_KEY" \
  'https://api.example.com/api/embarques/v1/embarques?desde=2025-01-01&hasta=2025-02-01&pagina=1&limite=100'
```

El ejemplo solicita enero completo. Usa fechas YYYY-MM-DD desde el
2024-11-23, con inicio incluido y fin excluido. Cada intervalo admite
entre 1 y 31 días. La primera página es 1 y el límite predeterminado es
100 registros, con un máximo de 200.

Lee los registros en datos. El campo total cuenta únicamente los registros
de esa página. Si hay_mas es true, incrementa pagina y conserva las fechas
y el límite. Termina cuando hay_mas sea false.

Ante un 401 verifica la clave. Ante un 422 revisa fechas y paginación.
Si recibes 503 espera unos segundos antes de reintentar.
