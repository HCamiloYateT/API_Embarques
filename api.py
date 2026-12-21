import hashlib
import json
import logging
import os
import re
from contextlib import closing
from datetime import date, timedelta
from typing import Annotated

import pyodbc
from conexion import cadena_odbc
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field

fecha_minima = date.fromisoformat(os.environ["FECHA_MINIMA"])
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
log = logging.getLogger("uvicorn.error")
campos = os.environ["CAMPOS_API"].split()
if len(set(c.lower() for c in campos)) != len(campos):
    raise ValueError("Campos duplicados")
if not campos or not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", c) for c in campos):
    raise ValueError("Revise CAMPOS_API")
proyeccion = ','.join(f'[{c}]' for c in campos)
sql = f"""SELECT {proyeccion} FROM dbo.v_api_embarques
WHERE cliente_id=? AND fecha_creacion>=? AND fecha_creacion<?
ORDER BY fecha_creacion,pedido_id,linea_id,anio,secuencia
OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"""


class Filtros(BaseModel):
    model_config = ConfigDict(extra="forbid")
    desde: date
    hasta: date
    pagina: int = Field(1, ge=1, le=1000)
    limite: int = Field(100, ge=1, le=200)


@app.middleware("http")
async def auditoria(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    log.info("embarques acceso=%s estado=%s", getattr(request.state, "alias", "-"),
             response.status_code)
    return response


@app.exception_handler(RequestValidationError)
async def invalido(request, exc):
    return JSONResponse({"detail": "Revise fechas y paginación"}, status_code=422)


def consultar(nit, f):
    with closing(pyodbc.connect(cadena_odbc(), timeout=5, autocommit=True)) as db:
        db.timeout = 15
        cur = db.cursor()
        cur.execute(sql, nit, f.desde, f.hasta + timedelta(days=1),
                    (f.pagina-1)*f.limite, f.limite+1)
        return [dict(zip(campos, row, strict=True)) for row in cur.fetchall()]


@app.get("/v1/embarques")
def embarques(request: Request, f: Annotated[Filtros, Query()],
              authorization: Annotated[str, Header()] = ""):
    if not re.fullmatch(r"Bearer [0-9a-f]{64}", authorization):
        raise HTTPException(401, "Acceso denegado")
    digest = hashlib.sha256(authorization[7:].encode()).hexdigest()
    try:
        acceso = json.loads(os.environ["ACCESOS"])[digest]
        nit = acceso["nit"]
        if not re.fullmatch("[0-9]{1,18}", nit) or int(nit) <= 0:
            raise ValueError
        request.state.alias = acceso["alias"]
    except (KeyError, TypeError, ValueError):
        raise HTTPException(401, "Acceso denegado") from None
    if not (fecha_minima <= f.desde <= f.hasta < date.max
            and (f.hasta-f.desde).days < 31):
        raise HTTPException(422, "Use hasta 31 días dentro del periodo autorizado")
    try:
        filas = consultar(nit, f)
    except (pyodbc.Error, KeyError, ValueError):
        raise HTTPException(503, "Consulta no disponible") from None
    return {"datos": filas[:f.limite], "pagina": f.pagina,
            "hay_mas": len(filas) > f.limite}
