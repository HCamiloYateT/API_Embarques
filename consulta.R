source("connect/lectura.R", encoding = "UTF-8")
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 4L)
# Reservar stdout para el resultado, incluso si racafeBD imprime mensajes.
sink(stderr())
hex <- do.call(leer_pagina, as.list(args))
sink()
cat(hex)
