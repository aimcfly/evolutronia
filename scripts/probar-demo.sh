#!/usr/bin/env bash
# Comprueba una demo desplegada sin cambiar su estado.
#
#   scripts/probar-demo.sh https://tu-demo.ejemplo.com
#
# Solo hace lecturas y dos POST que deben ser rechazados (reinicio sin token y con
# token falso). Sale con código 1 si algo falla; los avisos no cambian el código.
set -u

URL="${1:-}"
if [ -z "$URL" ]; then
  echo "Uso: $0 <URL de la demo>" >&2
  exit 2
fi
URL="${URL%/}"

fallas=0
ok() { printf '  OK     %s\n' "$1"; }
falla() { printf '  FALLA  %s\n' "$1"; fallas=$((fallas + 1)); }
aviso() { printf '  AVISO  %s\n' "$1"; }

codigo() { curl -s -o /dev/null -w '%{http_code}' --max-time 60 "$@"; }
cuerpo() { curl -s --max-time 60 "$@"; }

echo "Demo: $URL"

echo "Disponibilidad"
inicio="$(cuerpo "$URL/")"
if printf '%s' "$inicio" | grep -q 'id="root"'; then ok "el frontend carga"; else falla "el frontend no carga"; fi
if [ "$(cuerpo "$URL/api/health")" = '{"estado":"ok"}' ]; then ok "/api/health responde"; else falla "/api/health no responde"; fi
if cuerpo "$URL/api/finanzas" | grep -q '"plan"'; then ok "/api/finanzas trae datos"; else falla "/api/finanzas no trae datos"; fi

echo "Transporte"
http_url="http://${URL#https://}"
c="$(codigo "$http_url/")"
case "$c" in 301 | 302 | 307 | 308) ok "http redirige a https ($c)" ;; *) falla "http no redirige a https ($c)" ;; esac

echo "Exposición"
for ruta in /docs /redoc /openapi.json /api/docs /api/openapi.json; do
  if cuerpo "$URL$ruta" | grep -qiE 'swagger|redoc|"openapi"'; then
    falla "$ruta expone la documentación de la API"
  else
    ok "$ruta no expone la documentación"
  fi
done
for ruta in /.env /backend/.env /.git/config; do
  if cuerpo "$URL$ruta" | grep -qE '^[A-Z_]+=|\[core\]'; then falla "$ruta expone un archivo"; else ok "$ruta no expone nada"; fi
done

echo "Reinicio protegido"
c="$(codigo -X POST "$URL/api/demo/reiniciar")"
case "$c" in 401 | 403) ok "reiniciar sin token se rechaza ($c)" ;; *) falla "reiniciar sin token devuelve $c" ;; esac
c="$(codigo -X POST -H 'X-Demo-Token: token-falso' "$URL/api/demo/reiniciar")"
case "$c" in 401 | 403) ok "reiniciar con token falso se rechaza ($c)" ;; *) falla "reiniciar con token falso devuelve $c" ;; esac

echo "Encabezados"
enc="$(curl -sI --max-time 60 "$URL/" | tr -d '\r')"
for h in X-Content-Type-Options X-Frame-Options Referrer-Policy; do
  if printf '%s' "$enc" | grep -qi "^$h:"; then ok "$h"; else falla "falta $h"; fi
done
for h in Strict-Transport-Security Content-Security-Policy; do
  if printf '%s' "$enc" | grep -qi "^$h:"; then ok "$h"; else aviso "falta $h"; fi
done

echo
if [ "$fallas" -eq 0 ]; then
  echo "Resultado: sin fallas"
else
  echo "Resultado: $fallas falla(s)"
  exit 1
fi
