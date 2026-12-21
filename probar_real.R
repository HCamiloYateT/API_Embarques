# Ejecutar desde la raíz del proyecto. Solo el paquete interno autorizado.
local({
  carpeta <- "privado"
  paquete <- "privado.zip"
  archivos <- file.path(carpeta, c("pagina.local.sql", "campos_consultora.csv",
                                   "campos.env", "alias.txt"))
  preparar <- function() {
    if (isTRUE(nzchar(Sys.readlink(carpeta), keepNA = TRUE))) stop("Revise la carpeta privada")
    if (!dir.exists(carpeta) || !length(list.files(carpeta, all.files = TRUE, no.. = TRUE))) {
      if (!file.exists(paquete)) stop("Suba privado.zip a la raíz del proyecto")
      indice <- unzip(paquete, list = TRUE)
      stopifnot(!anyDuplicated(indice$Name), setequal(indice$Name, archivos),
                all(indice$Length > 0 & indice$Length < 1000000))
      if (!dir.exists(carpeta) && !dir.create(carpeta, mode = "0700")) stop("No se pudo crear privado/")
      stopifnot(all(Sys.chmod(carpeta, "0700")), all(Sys.chmod(paquete, "0600")))
      for (f in archivos) {
        con <- unz(paquete, f, open = "rb")
        datos <- tryCatch(readBin(con, "raw", 1000000L), finally = close(con))
        stopifnot(length(datos) == indice$Length[indice$Name == f])
        writeBin(datos, f)
      }
    }
    if (!all(file.exists(archivos))) stop("Carpeta privada incompleta. No se reemplazaron archivos.")
    stopifnot(!any(nzchar(Sys.readlink(archivos))), all(Sys.chmod(carpeta, "0700")),
              all(Sys.chmod(archivos, "0600")))
    alias <- readLines(archivos[4], warn = FALSE)
    stopifnot(length(alias) == 1L, grepl("^[A-Za-z0-9_-]+$", alias))
    campos <- readLines(archivos[3], warn = FALSE)
    linea <- grep('^CAMPOS_API=".*"$', campos, value = TRUE)
    stopifnot(length(linea) == 1L, "TOTAL_CAMPOS_API=85" %in% campos)
    nombres <- strsplit(sub('"$', '', sub('^CAMPOS_API="', '', linea)), " ")[[1]]
    dic <- read.csv2(archivos[2], fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE)[[1]]
    stopifnot(length(nombres) == 85L, !anyDuplicated(nombres), identical(dic, nombres))
    alias
  }
  ejecutar <- function() {
    alias <- preparar()
    anteriores <- Sys.getenv(c("R_DB_ALIAS","PRUEBA_R_DIR"), unset = NA_character_)
    on.exit(for (n in names(anteriores)) {
      if (is.na(anteriores[n])) Sys.unsetenv(n) else do.call(Sys.setenv, as.list(anteriores[n]))
    })
    Sys.setenv(R_DB_ALIAS = alias, PRUEBA_R_DIR = normalizePath(carpeta))
    source("probar.R", local = TRUE, encoding = "UTF-8")
  }
  ejecutar()
})
