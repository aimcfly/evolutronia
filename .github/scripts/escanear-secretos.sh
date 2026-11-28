#!/usr/bin/env bash
# Escaneo de secretos sobre TODO el historial, con el binario de gitleaks fijado
# por checksum. Reemplaza al hook gitleaks de pre-commit, que solo mira lo que
# esta en el indice de git (en CI no hay nada: no escanea nada). Aqui se usa
# `gitleaks git` sobre el historial completo, por eso el checkout debe ser con
# `fetch-depth: 0`.
#
# GITLEAKS_BIN: solo para pruebas locales; si esta definido se usa ese binario y
# no se descarga nada. En CI no se define.
set -euo pipefail

VERSION="8.30.1"
SHA256="551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb" # gitleaks_8.30.1_linux_x64.tar.gz

# RIESGO: gitleaks lee .gitleaks.toml y .gitleaksignore del propio repo, asi que un
# push puede permitir (allowlist) su propio secreto. No se puede impedir desde aqui
# sin romper las listas legitimas; se AVISA para que una persona las revise.
for lista in .gitleaks.toml .gitleaksignore; do
  if [ -e "$lista" ]; then
    echo "::warning file=$lista::el repo tiene $lista: gitleaks lo obedece, revisa que no oculte secretos reales"
  fi
done
if [ -n "${GITHUB_BASE_REF:-}" ] && git rev-parse --verify -q "origin/${GITHUB_BASE_REF}" >/dev/null; then
  cambios="$(git diff --name-only "origin/${GITHUB_BASE_REF}...HEAD" -- .gitleaks.toml .gitleaksignore || true)"
  if [ -n "$cambios" ]; then
    echo "::warning::este cambio modifica la lista de permitidos de gitleaks: $(echo $cambios)"
  fi
fi

if [ -z "${GITLEAKS_BIN:-}" ]; then
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/gitleaks.tar.gz" \
    "https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}/gitleaks_${VERSION}_linux_x64.tar.gz"
  echo "${SHA256}  $tmp/gitleaks.tar.gz" | sha256sum -c -
  tar -xzf "$tmp/gitleaks.tar.gz" -C "$tmp" gitleaks
  GITLEAKS_BIN="$tmp/gitleaks"
fi

# --redact: el valor del secreto no se imprime en el log de CI.
"$GITLEAKS_BIN" git --redact --no-banner --verbose .
