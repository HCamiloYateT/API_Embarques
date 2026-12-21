"""Aplicación independiente para un cliente OAuth con alcance sobre toda la vista."""
import os
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated

import jwt
from pydantic import Field
import pyodbc
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError

from api import auditoria, campos, fecha_minima, Filtros, invalido, log, proyeccion
from conexion import cadena_odbc
from lector_r import pagina_r

motor = os.getenv("LECTOR_API", "odbc")
if motor not in ("odbc", "r"):
    raise RuntimeError("LECTOR_API inválido")

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
app.middleware("http")(auditoria)
app.add_exception_handler(RequestValidationError, invalido)
emisor, audiencia, cliente = (os.environ[k].strip() for k in
                              ("JWT_ISSUER", "JWT_AUDIENCE", "JWT_CLIENT_ID"))
llave = load_pem_public_key(Path(os.environ["JWT_PUBLIC_KEY"]).read_bytes())
def validar_campos(columnas):
    esperado = int(os.getenv("TOTAL_CAMPOS_API", "40"))
    internos = {"fecha_creacion", "cliente_id", "pedido_id", "linea_id", "anio", "secuencia"}
    if not 1 <= esperado <= 1024 or len(columnas) != esperado:
        raise RuntimeError("Revise el total de columnas autorizadas")
    if internos.intersection(c.lower() for c in columnas):
        raise RuntimeError("Columna de uso interno")


validar_campos(campos)
if not (emisor.startswith("https://") and audiencia and cliente
        and isinstance(llave, RSAPublicKey) and llave.key_size >= 2048
        and os.environ.get("SQL_AUTH") == "sys"):
    raise RuntimeError("Revise configuración externa")

base = f"""FROM dbo.v_api_embarques
WHERE fecha_creacion>=? AND fecha_creacion<?
ORDER BY fecha_creacion,cliente_id,pedido_id,linea_id,anio,secuencia"""
sql = f"SELECT {proyeccion} {base} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"


def autorizar(header):
    try:
        esquema, token = header.split()
        if esquema.lower() != "bearer" or len(token) > 8192:
            raise ValueError
        datos = jwt.decode(token, llave, algorithms=["RS256"], issuer=emisor,
                           audience=audiencia, options={"require": [
                               "exp", "iat", "client_id", "scope"], "strict_aud": True})
        if (any(type(datos[k]) is not int for k in ("iat", "exp"))
                or not 0 < datos["exp"] - datos["iat"] <= 900):
            raise ValueError
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        raise HTTPException(401, "Token inválido", headers={"WWW-Authenticate": "Bearer"}) from None
    if (datos["client_id"] != cliente or not isinstance(datos["scope"], str)
            or "embarques.read.all" not in datos["scope"].split()):
        raise HTTPException(403, "Permiso insuficiente")


class FiltrosExternos(Filtros):
    pagina: int = Field(1, ge=1, le=10000000)


@app.get("/v1/embarques")
def listar(request: Request, f: Annotated[FiltrosExternos, Query()],
           authorization: Annotated[str, Header()] = ""):
    autorizar(authorization)
    request.state.alias = "consultora"
    if not fecha_minima <= f.desde <= f.hasta < date.max or (f.hasta-f.desde).days >= 31:
        raise HTTPException(422, "Rango de fechas inválido")
    try:
        if motor == "r":
            filas = pagina_r(f, campos)
        else:
            with closing(pyodbc.connect(cadena_odbc(), timeout=5, autocommit=True)) as db:
                db.timeout = 15
                cur = db.cursor()
                cur.execute(sql, f.desde, f.hasta + timedelta(days=1),
                            (f.pagina-1)*f.limite, f.limite+1)
                filas = cur.fetchall()
    except (pyodbc.Error, KeyError, ValueError):
        raise HTTPException(503, "Consulta no disponible") from None
    datos = [dict(zip(campos, row, strict=True)) for row in filas[:f.limite]]
    log.info("consultora desde=%s hasta=%s pagina=%s filas=%s",
             f.desde, f.hasta, f.pagina, len(datos))
    return {"datos": datos, "pagina": f.pagina, "hay_mas": len(filas) > f.limite}


if __name__ == "__main__":
    try:
        if motor == "r":
            pagina_r(FiltrosExternos(desde=fecha_minima, hasta=fecha_minima, limite=1), campos)
            raise SystemExit(0)
        with closing(pyodbc.connect(cadena_odbc(), timeout=5, autocommit=True)) as db:
            db.timeout = 15
            db.cursor().execute(f"SELECT TOP (0) {proyeccion} {base}", fecha_minima, fecha_minima)
    except (pyodbc.Error, KeyError, ValueError):
        raise SystemExit("Revise conexión, permisos y vista") from None
