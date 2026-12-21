# Servicio de embarques en OEAPP

Actualiza la copia del proyecto con el usuario responsable de Git tras integrar
la rama. Conserva la sesión manual hasta terminar las verificaciones.

## Verificación sin interrumpir el servicio

Como root, ejecuta desde Bash en OEAPP.

```bash
cd /home/compartido/APP/1_Analitica/API_Embarques
systemd-analyze verify "$PWD/deploy/api-embarques.service"
runuser -u htamara -- env -i HOME="$(getent passwd htamara | cut -d: -f6)" \
  PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 R_LIBS_SITE=/opt/R/library/4.5 \
  /usr/local/bin/python3.10 deploy/iniciar.py --check
```

Continúa solo si ambas verificaciones terminan correctamente. El lanzador
lee el archivo ~/.Renviron de htamara mediante R y transfiere únicamente
SYS_UID, SYS_PWD y EMBARQUES_API_KEY. Si falta una variable, comprueba que
esté definida en ese archivo o en el entorno del servicio. Las exportaciones
de una terminal no se conservan al reiniciar. Mantén el archivo privado
(modo 600). No pegues secretos en Git, el archivo .service ni el chat.

## Activación por root

Revisa la unidad antes de instalarla. Si ya existe una unidad con ese nombre,
revisa su contenido con systemctl cat antes de reemplazarla.

```bash
install -o root -g root -m 0644 deploy/api-embarques.service /etc/systemd/system/
systemctl daemon-reload
ss -ltnp 'sport = :8020'
```

En la terminal de htamara, identifica con `jobs -l` el Uvicorn manual
de embarques en 8020. Si sigue como trabajo 1, usa `fg %1` y Ctrl+C.
Si cambió el número, usa el correspondiente. No detengas el portal de 8019.

Como root, confirma que 8020 esté libre antes de iniciar.

```bash
ss -ltnp 'sport = :8020'
systemctl enable --now api-embarques.service
systemctl is-enabled api-embarques.service
systemctl status api-embarques.service --no-pager
curl --retry 8 --retry-connrefused -fsS http://127.0.0.1:8020/health
```

Si el curl instalado no admite --retry-connrefused, espera unos segundos y
ejecuta `curl -fsS http://127.0.0.1:8020/health`.

## Consulta real

Desde la sesión de htamara que ya tiene la clave exportada, comprueba
que sin clave devuelve 401 y con clave devuelve 200. El ejemplo descarta
los registros y evita poner la clave en los argumentos de curl.

```bash
url='http://127.0.0.1:8020/v1/embarques?desde=2026-01-01&hasta=2026-01-05&pagina=1&limite=2'
curl -sS -o /dev/null -w '%{http_code}\n' "$url"
printf 'X-API-Key: %s\n' "$EMBARQUES_API_KEY" | curl -sS -H @- -o /dev/null -w '%{http_code}\n' "$url"
```

## Operación

- Diagnóstico local con `journalctl -u api-embarques -n 40 --no-pager`.
- Tras cambiar las credenciales o el código usa `systemctl restart api-embarques`.
- Tras modificar la unidad vuelve a instalarla y ejecuta
  `systemctl daemon-reload` antes de reiniciar el servicio.
- Para volver al arranque manual ejecuta `systemctl disable --now api-embarques`
  y usa el comando del README desde la sesión configurada de htamara.
