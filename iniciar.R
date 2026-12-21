# Ejecutar solo en el servidor desde la carpeta del proyecto.
necesarias <- c("SYS_UID", "SYS_PWD", "SQL_SERVER", "SQL_DATABASE",
                "CAMPOS_API", "FECHA_MINIMA", "ACCESOS")
faltan <- necesarias[!nzchar(Sys.getenv(necesarias))]
if (length(faltan)) stop("Faltan variables de entorno: ", paste(faltan, collapse = ", "))
(function() {
  python <- Sys.getenv("API_PYTHON", unset = if (.Platform$OS.type == "windows") "python" else "/usr/local/bin/python3.10")
  anterior <- Sys.getenv("SQL_AUTH", unset = NA_character_)
  on.exit(if (is.na(anterior)) Sys.unsetenv("SQL_AUTH") else Sys.setenv(SQL_AUTH = anterior))
  Sys.setenv(SQL_AUTH = "sys")
  if (system2(python, "verificar.py") != 0L) stop("Falló la verificación previa")
  estado <- system2(python, c("-m", "uvicorn", "api:app", "--host", "127.0.0.1",
                               "--no-access-log"))
  if (estado != 0L) stop("El servidor terminó con error")
})()
