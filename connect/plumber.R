Sys.setenv(TZ = "America/Bogota", LANG = "C.UTF-8", LC_ALL = "C.UTF-8")
invisible(Sys.setlocale("LC_ALL", "C.UTF-8"))

library(plumber)
library(jsonlite)

source("lectura.R", encoding = "UTF-8")

api_key_valida <- function(req) {
  esperada <- Sys.getenv("EMBARQUES_API_KEY")
  recibida <- req$HTTP_X_API_KEY %||% ""
  nzchar(esperada) && identical(recibida, esperada)
}

`%||%` <- function(x, y) if (is.null(x)) y else x

decode_payload <- function(hex) {
  bytes <- as.raw(strtoi(substring(hex, seq(1, nchar(hex), 2),
                          seq(2, nchar(hex), 2)), 16L))
  valores <- as.integer(bytes)
  unidades <- valores[seq.int(1L, length(valores), by = 2L)] +
    256L * valores[seq.int(2L, length(valores), by = 2L)]
  intToUtf8(unidades)
}

#* Consulta el cuadro de embarques
#* @param desde Fecha inicial, formato YYYY-MM-DD
#* @param hasta Fecha final, formato YYYY-MM-DD
#* @param pagina Número de página
#* @param limite Máximo 200 registros por página
#* @get /v1/embarques
function(req, res, desde, hasta, pagina = 1, limite = 100) {
  if (!api_key_valida(req)) {
    res$status <- 401
    return(list(error = "No autorizado"))
  }

  inicio <- tryCatch(as.Date(desde), error = function(e) NA)
  fin <- tryCatch(as.Date(hasta), error = function(e) NA)
  pagina <- suppressWarnings(as.integer(pagina))
  limite <- suppressWarnings(as.integer(limite))
  minimo <- as.Date("2024-11-23")

  if (is.na(inicio) || is.na(fin) || is.na(pagina) || is.na(limite) ||
      inicio >= fin || pagina < 1L || limite < 1L || limite > 200L ||
      inicio < minimo || as.numeric(fin - inicio) > 31) {
    res$status <- 422
    return(list(error = "Parámetros inválidos"))
  }

  resultado <- tryCatch({
    hex <- leer_pagina(format(inicio, "%Y%m%d"), format(fin, "%Y%m%d"),
                       as.character((pagina - 1L) * limite),
                       as.character(limite + 1L))
    filas <- fromJSON(decode_payload(hex), simplifyVector = FALSE)
    lapply(filas, function(fila) {
      lapply(fila, function(valor) {
        if (is.null(valor)) {
          jsonlite::unbox(NA)
        } else if (is.list(valor) && length(valor) == 1L) {
          jsonlite::unbox(valor[[1L]])
        } else if (length(valor) == 1L) {
          jsonlite::unbox(valor)
        } else {
          valor
        }
      })
    })
  }, error = function(e) {
    res$status <- 503
    list(error = "Consulta no disponible")
  })

  if (is.list(resultado) && identical(names(resultado), "error")) return(resultado)
  hay_mas <- length(resultado) > limite
  if (hay_mas) resultado <- resultado[seq_len(limite)]
  list(desde = jsonlite::unbox(desde), hasta = jsonlite::unbox(hasta),
       pagina = jsonlite::unbox(pagina), limite = jsonlite::unbox(limite),
       hay_mas = jsonlite::unbox(hay_mas), total = jsonlite::unbox(length(resultado)),
       datos = resultado)
}
