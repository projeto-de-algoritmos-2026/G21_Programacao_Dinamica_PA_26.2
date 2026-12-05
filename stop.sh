#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$SCRIPT_DIR/.petquest.pid"

if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    kill "$PID" 2>/dev/null || true
    echo "[PetQuest] Servidor encerrado com sucesso (PID $PID)."
  else
    echo "[PetQuest] Processo registrado nao estava mais ativo."
  fi
  rm -f "$PID_FILE"
else
  echo "[PetQuest] Nenhum servidor em execucao foi encontrado."
fi
