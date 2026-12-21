"""Preparar el entorno de OEAPP antes de reemplazar este proceso por Uvicorn."""
import os
from pathlib import Path
import subprocess
import sys

VARIABLES = ("SYS_UID", "SYS_PWD", "EMBARQUES_API_KEY")


def preparar():
    os.chdir(Path(__file__).resolve().parents[1])
    if not os.access("privado/pagina.local.sql", os.R_OK):
        sys.exit("Sin acceso a privado/pagina.local.sql")
    # R interpreta las comillas y sustituciones de .Renviron. Solo se
    # transfieren estas tres variables, sin escribir secretos en el diario.
    resultado = subprocess.run(
        ["Rscript", "--vanilla", "-e", """
        if (!isTRUE(readRenviron(path.expand("~/.Renviron")))) quit(status=2)
        for (nombre in commandArgs(trailingOnly=TRUE)) {
            cat(Sys.getenv(nombre), intToUtf8(31), sep="")
        }
        """, *VARIABLES],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15,
    )
    valores = resultado.stdout.split(b"\x1f")
    if resultado.returncode or len(valores) != len(VARIABLES) + 1 or valores[-1]:
        sys.exit("No se pudo leer ~/.Renviron del usuario de servicio")
    for nombre, valor in zip(VARIABLES, valores):
        if not valor.strip():
            sys.exit(f"Falta {nombre} en el entorno del servicio o en ~/.Renviron")
        os.environb[nombre.encode()] = valor

    entorno = os.environ.copy()
    entorno.pop("EMBARQUES_API_KEY")
    prueba = subprocess.run(
        ["Rscript", "--vanilla", "-e",
         'stopifnot(requireNamespace("racafeBD", quietly=TRUE))'],
        env=entorno, timeout=30, capture_output=True,
    )
    if prueba.returncode:
        sys.exit("Rscript no pudo cargar racafeBD. Revisa R_LIBS_SITE y permisos.")


if __name__ == "__main__":
    preparar()
    if sys.argv[1:] == ["--check"]:
        from uvicorn.importer import import_from_string

        sys.path.insert(0, os.getcwd())
        import_from_string("api:app")
        print("Configuración local correcta. SQL Server pendiente de prueba.")
    elif len(sys.argv) == 1:
        os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "api:app",
                                  "--host", "127.0.0.1", "--port", "8020"])
    else:
        sys.exit("Uso: iniciar.py [--check]")
