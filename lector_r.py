import json
import os
import subprocess
from datetime import timedelta
from pathlib import Path
from threading import BoundedSemaphore

cupos = BoundedSemaphore(2)


def pagina_r(f, campos):
    cmd = [os.environ["R_SCRIPT_BIN"], "--vanilla", str(Path(__file__).with_name("lectura.R")),
           f.desde.strftime("%Y%m%d"), (f.hasta + timedelta(days=1)).strftime("%Y%m%d"),
           str((f.pagina-1)*f.limite), str(f.limite+1)]
    if not Path(cmd[0]).is_absolute() or not cupos.acquire(blocking=False):
        raise ValueError("Lector no disponible")
    try:
        salida = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                stdin=subprocess.DEVNULL, timeout=30, check=True)
        filas = json.loads(bytes.fromhex(salida.stdout.decode("ascii")).decode("utf-16-le"))
        if not isinstance(filas, list) or len(filas) > f.limite+1:
            raise ValueError("Página inválida")
        if any(not isinstance(row, dict) or set(row) != set(campos) for row in filas):
            raise ValueError("Columnas no autorizadas")
        return [[row[k] for k in campos] for row in filas]
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("Error de lectura") from exc
    finally:
        cupos.release()
