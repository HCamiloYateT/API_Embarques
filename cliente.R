# Instalar httr2 en RStudio. Para pruebas en el mismo equipo.
clave <- Sys.getenv("EMBARQUES_TOKEN")
stopifnot(nchar(clave) == 64)
respuesta <- httr2::request("http://127.0.0.1:8000/v1/embarques") |>
  httr2::req_auth_bearer_token(clave) |>
  httr2::req_url_query(desde="2025-01-01", hasta="2025-01-31", pagina=1, limite=100) |>
  httr2::req_perform() |>
  httr2::resp_body_json(simplifyVector=TRUE)
embarques <- respuesta$datos
print(respuesta$hay_mas)
