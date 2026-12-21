# El archivo SQL y el alias de conexión los controla el administrador.
leer_pagina <- function(desde, fin, salto, cantidad,
                        consultar = racafeBD::ConsultaSistema) {
  valores <- c(desde, fin, salto, cantidad)
  stopifnot(length(valores) == 4L, all(grepl("^[0-9]{1,10}$", valores)),
            nchar(desde) == 8L, nchar(fin) == 8L,
            as.numeric(salto) <= 2000000000, as.numeric(cantidad) %in% 1:201)
  dias <- as.numeric(as.Date(fin, "%Y%m%d") - as.Date(desde, "%Y%m%d"))
  stopifnot(isTRUE(dias >= 1 && dias <= 31))
  alias <- Sys.getenv("R_DB_ALIAS")
  ruta <- Sys.getenv("R_SQL_FILE")
  stopifnot(nzchar(alias), file.exists(ruta))
  sql <- paste(readLines(ruta, encoding = "UTF-8", warn = FALSE), collapse = "\n")
  for (i in seq_along(valores)) {
    marca <- c("{desde}", "{fin}", "{salto}", "{cantidad}")[i]
    stopifnot(grepl(marca, sql, fixed = TRUE))
    sql <- gsub(marca, valores[i], sql, fixed = TRUE)
  }
  res <- consultar(alias, sql)
  stopifnot(is.data.frame(res), identical(names(res), "payload"), nrow(res) == 1L)
  hex <- res[[1]][1]
  stopifnot(is.character(hex), !is.na(hex), nchar(hex) %% 4L == 0L,
            grepl("^[0-9A-Fa-f]+$", hex))
  hex
}
