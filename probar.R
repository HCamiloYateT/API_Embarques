# Desde la raíz del proyecto, ejecutar source("probar.R") en RStudio.
local({
  if (!requireNamespace("jsonlite", quietly = TRUE)) stop("Se requiere jsonlite")
  source("lectura.R", local = TRUE, encoding = "UTF-8")

  validar <- function(hex, esperados) {
    i <- seq.int(1L, nchar(hex), by = 2L)
    bin <- as.raw(strtoi(substring(hex, i, i + 1L), base = 16L))
    texto <- iconv(list(bin), from = "UTF-16LE", to = "UTF-8")
    filas <- jsonlite::fromJSON(texto, simplifyVector = FALSE)
    if (!length(filas)) stop("Sin filas en enero de 2025. Verifique el periodo.")
    stopifnot(length(esperados) == 85L, !anyDuplicated(esperados),
              all(nzchar(esperados)), length(filas) <= 10L,
              all(vapply(filas, function(f) {
                length(f) == 85L && setequal(names(f), esperados)
              }, logical(1))))
    filas
  }

  ejecutar <- function() {
    opciones <- Sys.getenv(c("R_DB_ALIAS", "R_SQL_FILE"), unset = NA_character_)
    on.exit(for (n in names(opciones)) {
      if (is.na(opciones[n])) Sys.unsetenv(n) else do.call(Sys.setenv, as.list(opciones[n]))
    })
    carpeta <- Sys.getenv("PRUEBA_R_DIR")
    if (nzchar(carpeta)) {
      stopifnot(requireNamespace("racafeBD", quietly = TRUE),
                all(nzchar(Sys.getenv(c("SYS_UID", "SYS_PWD", "R_DB_ALIAS")))))
      ruta <- file.path(carpeta, "pagina.local.sql")
      esperados <- read.csv2(file.path(carpeta, "campos_consultora.csv"),
                             fileEncoding = "UTF-8-BOM")[[1]]
      Sys.setenv(R_SQL_FILE = normalizePath(ruta, mustWork = TRUE))
      hex <- tryCatch(leer_pagina("20250101", "20250201", "0", "10"),
                      error = function(e) stop("Revise conexión, plantilla y permisos.", call. = FALSE))
      filas <- validar(hex, esperados)
      cat("Consulta real. Filas verificadas:", length(filas), "\n")
    } else {
      ruta <- tempfile()
      on.exit(unlink(ruta), add = TRUE)
      writeLines("SELECT '{desde}', '{fin}', {salto}, {cantidad}", ruta)
      Sys.setenv(R_SQL_FILE = ruta, R_DB_ALIAS = "demo")
      esperados <- paste0("campo_", seq_len(85))
      fila <- setNames(as.list(seq_len(85)), esperados)
      fila[1:3] <- list("Total / / Total /", "Sí", NULL)
      simular <- function(alias, sql) {
        stopifnot(alias == "demo", sql == "SELECT '20250101', '20250201', 0, 10")
        json <- jsonlite::toJSON(list(fila), auto_unbox = TRUE, null = "null")
        bytes <- iconv(as.character(json), from = "UTF-8", to = "UTF-16LE", toRaw = TRUE)[[1]]
        data.frame(payload = paste(as.character(bytes), collapse = ""))
      }
      hex <- leer_pagina("20250101", "20250201", "0", "10", simular)
      filas <- validar(hex, esperados)
      stopifnot(identical(filas[[1]][1:3], fila[1:3]),
                inherits(try(validar(hex, rev(paste0("otro", 1:85))), silent = TRUE), "try-error"),
                inherits(try(leer_pagina("20250101", "20250201", "0;", "10", simular),
                             silent = TRUE), "try-error"))
      cat("Prueba simulada correcta. Sin conexión SQL.\n")
    }
    cat("Campos por fila: 85\n")
  }
  ejecutar()
})
