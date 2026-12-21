"""Comprobar configuración y permisos sin devolver filas comerciales."""
import json
import os
import re
import sys
from contextlib import closing

import pyodbc


def verificar():
    import api

    accesos = json.loads(os.environ["ACCESOS"])
    if not isinstance(accesos, dict) or not accesos:
        raise ValueError
    for clave, datos in accesos.items():
        if not (re.fullmatch("[a-f0-9]{64}", clave)
                and isinstance(datos, dict)
                and re.fullmatch("[0-9]{1,18}", datos["nit"])
                and int(datos["nit"]) > 0
                and re.fullmatch("[A-Za-z0-9_.-]{1,64}", datos["alias"])):
            raise ValueError
    consulta = api.sql.replace("SELECT ", "SELECT TOP (0) ", 1).split("OFFSET")[0]
    with closing(pyodbc.connect(api.cadena_odbc(), timeout=5, autocommit=True)) as db:
        db.timeout = 15
        db.cursor().execute(consulta, "0", api.fecha_minima, api.fecha_minima)


def main():
    try:
        verificar()
    except pyodbc.Error:
        print("Revise controlador, conexión, certificado, vista y permisos.", file=sys.stderr)
        return 1
    except (KeyError, ValueError, TypeError, OverflowError):
        print("Revise variables de entorno, campos y accesos.", file=sys.stderr)
        return 1
    print("Configuración y consulta sin filas verificadas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
