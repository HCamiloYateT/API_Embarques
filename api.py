import json
import os
import secrets
import subprocess
from datetime import date
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader

app = FastAPI(title="API de embarques", version="1.0")
clave = APIKeyHeader(name="X-API-Key", auto_error=False)
cupos = BoundedSemaphore(2)


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok", "application": "API de embarques"}


@app.exception_handler(HTTPException)
async def error_http(request, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def error_parametros(request, exc):
    return JSONResponse({"error": "Parámetros inválidos"}, status_code=422)


def autorizar(recibida: str | None = Security(clave)):
    esperada = os.getenv("EMBARQUES_API_KEY")
    if not esperada or not secrets.compare_digest(esperada.encode(), (recibida or "").encode()):
        raise HTTPException(401, "No autorizado")


def consultar(desde, hasta, salto, cantidad):
    if not cupos.acquire(blocking=False):
        raise HTTPException(503, "Consulta no disponible")
    try:
        entorno = dict(os.environ, TZ="America/Bogota", LANG="C.UTF-8", LC_ALL="C.UTF-8")
        entorno.pop("EMBARQUES_API_KEY", None)
        salida = subprocess.run(
            [os.getenv("R_SCRIPT_BIN", "Rscript"), "--vanilla", "R/consulta.R",
             desde.strftime("%Y%m%d"), hasta.strftime("%Y%m%d"), str(salto), str(cantidad)],
            cwd=Path(__file__).resolve().parent, env=entorno, check=True, timeout=30,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        datos = bytes.fromhex(salida.stdout.decode("ascii")).decode("utf-16-le")
        filas = json.loads(datos)
        if (not isinstance(filas, list) or len(filas) > cantidad
                or any(not isinstance(f, dict) for f in filas)):
            raise ValueError
        for fila in filas:
            for campo, valor in fila.items():
                if isinstance(valor, list) and len(valor) == 1:
                    fila[campo] = valor[0]
        return filas
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        raise HTTPException(503, "Consulta no disponible") from None
    finally:
        cupos.release()


Fecha = Annotated[str, Query(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]


@app.get("/v1/embarques", dependencies=[Security(autorizar)],
         responses={401: {"description": "No autorizado"},
                    422: {"description": "Parámetros inválidos"},
                    503: {"description": "Consulta no disponible"}})
def embarques(desde: Fecha, hasta: Fecha, pagina: Annotated[int, Query(ge=1)] = 1,
              limite: Annotated[int, Query(ge=1, le=200)] = 100):
    """Consulta desde la fecha inicial incluida hasta la fecha final excluida, máximo 31 días."""
    try:
        inicio, fin = date.fromisoformat(desde), date.fromisoformat(hasta)
    except ValueError:
        raise HTTPException(422, "Parámetros inválidos") from None
    salto = (pagina - 1) * limite
    if inicio < date(2024, 11, 23) or not 1 <= (fin - inicio).days <= 31 or salto > 2_000_000_000:
        raise HTTPException(422, "Parámetros inválidos")
    filas = consultar(inicio, fin, salto, limite + 1)
    return JSONResponse(
        dict(desde=desde, hasta=hasta, pagina=pagina, limite=limite,
             hay_mas=len(filas) > limite, total=min(len(filas), limite), datos=filas[:limite]),
        headers={"Cache-Control": "no-store"},
    )
