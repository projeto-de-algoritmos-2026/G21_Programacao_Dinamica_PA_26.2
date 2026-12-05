#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-5000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$SCRIPT_DIR/.petquest.pid"
URL="http://127.0.0.1:${PORT}"
STOPPED=0

# Camada 1: Encerramento gracioso via HTTP
if command -v curl >/dev/null 2>&1; then
  if curl -fsS -X POST "${URL}/api/shutdown" >/dev/null 2>&1; then
    sleep 0.5
    STOPPED=1
  fi
fi

# Camada 2: Encerramento por PID salvo
if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    kill "$PID" 2>/dev/null || true
    sleep 0.3
    kill -9 "$PID" 2>/dev/null || true
    STOPPED=1
  fi
  rm -f "$PID_FILE"
fi

if [ "$STOPPED" -eq 1 ]; then
  echo "[PetQuest] Servidor encerrado com sucesso e porta ${PORT} liberada."
else
  echo "[PetQuest] Nenhum servidor em execucao foi encontrado na porta ${PORT}."
fi
