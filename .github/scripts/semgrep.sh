#!/usr/bin/env bash
# Analisis estatico con Semgrep en lugar de CodeQL (que exige Advanced Security).
# Sin cuenta ni subida de codigo:
#   - Subcomando `scan`, no el modo CI de semgrep (ese exige login y sube hallazgos).
#   - --metrics=off y --disable-version-check: no envia telemetria ni consulta versiones.
#   - Las reglas vienen del repo semgrep/semgrep-rules clonado al SHA fijado
#     (solo se DESCARGAN reglas; el codigo del proyecto no sale del runner).
# Los hallazgos de severidad ERROR hacen fallar el job; WARNING e INFO solo se reportan.
#
# SEMGREP_LENGUAJES: carpetas de semgrep-rules a usar (p. ej. "python" o "javascript typescript").
# SEMGREP_RULES_DIR / SEMGREP_CONFIG_EXTRA: solo para pruebas; evitan el clon o suman reglas.
# SEMGREP_EXIGIR_HALLAZGOS=1: falla si no hay NINGUN hallazgo (se usa con una muestra mala
# conocida para comprobar en CI que las reglas fijadas cargan y disparan).
# Bloquean: ERROR, HIGH y CRITICAL. Un error de carga o de analisis tambien hace fallar.
set -euo pipefail

REGLAS_SHA="16b9e6d45f10649f6a531ec4838ed9924372c3bc" # semgrep/semgrep-rules, rama develop, 2026-10-21
LENGUAJES="${SEMGREP_LENGUAJES:?define SEMGREP_LENGUAJES}"

reglas="${SEMGREP_RULES_DIR:-}"
if [ -z "$reglas" ]; then
  reglas="$(mktemp -d)"
  git init -q "$reglas"
  git -C "$reglas" fetch -q --depth 1 https://github.com/semgrep/semgrep-rules.git "$REGLAS_SHA"
  git -C "$reglas" checkout -q FETCH_HEAD
  [ "$(git -C "$reglas" rev-parse HEAD)" = "$REGLAS_SHA" ] || { echo "semgrep-rules no esta en el SHA fijado"; exit 1; }
fi

config=()
for l in $LENGUAJES; do config+=(--config "$reglas/$l"); done
[ -n "${SEMGREP_CONFIG_EXTRA:-}" ] && config+=(--config "$SEMGREP_CONFIG_EXTRA")

salida="$(mktemp)"
semgrep scan "${config[@]}" --metrics=off --disable-version-check --json-output="$salida"

python3 - "$salida" "${SEMGREP_EXIGIR_HALLAZGOS:-0}" <<'PY'
import json, sys
r = json.load(open(sys.argv[1], encoding="utf-8"))
exigir = sys.argv[2] == "1"
sev = [x["extra"]["severity"] for x in r.get("results", [])]
bloqueantes = [s for s in sev if s in ("ERROR", "HIGH", "CRITICAL")]
errores = [e for e in r.get("errors", []) if e.get("level", "error") != "warn"]
print(f"semgrep: {len(bloqueantes)} bloqueantes (ERROR/HIGH/CRITICAL), {sev.count('WARNING')} WARNING, {sev.count('INFO')} INFO, {len(errores)} errores")
if errores:
    print("semgrep: errores al cargar reglas o analizar (el job falla: un escaneo roto no es un escaneo limpio):")
    for e in errores[:10]:
        print("  -", e.get("type"), str(e.get("message", ""))[:200])
    sys.exit(1)
if exigir and not sev:
    print("semgrep: se exigian hallazgos (muestra mala conocida) y no hubo ninguno: las reglas fijadas no cargaron o no dispararon.")
    sys.exit(1)
if bloqueantes:
    print("semgrep: hay hallazgos bloqueantes; el job falla.")
    sys.exit(1)
PY
