#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-5000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PID_FILE="$SCRIPT_DIR/.petquest.pid"
LOG_FILE="$SCRIPT_DIR/petquest.log"
URL="http://127.0.0.1:${PORT}"

if [ -f "$PID_FILE" ]; then
  OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    echo "[PetQuest] O servidor ja esta em execucao (PID $OLD_PID) em $URL"
    exit 0
  fi
  rm -f "$PID_FILE"
fi

PYTHON_BIN="$(command -v python3 || command -v python || true)"
if [ -z "$PYTHON_BIN" ]; then
  echo "[PetQuest] Erro: Python 3 nao encontrado. Instale o Python 3.11+ e tente novamente."
  exit 1
fi

if [ ! -x "$SCRIPT_DIR/.venv/bin/python" ]; then
  echo "[PetQuest] Criando ambiente virtual (.venv)..."
  "$PYTHON_BIN" -m venv "$SCRIPT_DIR/.venv"
fi

VENV_PY="$SCRIPT_DIR/.venv/bin/python"

if ! "$VENV_PY" -c "import flask" >/dev/null 2>&1; then
  echo "[PetQuest] Instalando dependencias..."
  "$VENV_PY" -m pip install --upgrade pip --quiet
  "$VENV_PY" -m pip install -r "$SCRIPT_DIR/requirements.txt" --quiet
fi

echo "[PetQuest] Iniciando servidor em $URL ..."
nohup "$VENV_PY" "$SCRIPT_DIR/app.py" --host 127.0.0.1 --port "$PORT" --no-browser >"$LOG_FILE" 2>&1 &
SERVER_PID=$!
echo "$SERVER_PID" >"$PID_FILE"

for _ in $(seq 1 30); do
  if "$VENV_PY" -c "import urllib.request; urllib.request.urlopen('${URL}/api/health', timeout=1)" >/dev/null 2>&1; then
    echo "[PetQuest] Aplicacao pronta em $URL (PID $SERVER_PID)"
    echo "[PetQuest] Para encerrar, execute: ./stop.sh ou clique em 'Encerrar Servidor' no navegador."
    if command -v xdg-open >/dev/null 2>&1; then
      xdg-open "$URL" >/dev/null 2>&1 || true
    elif command -v open >/dev/null 2>&1; then
      open "$URL" >/dev/null 2>&1 || true
    fi
    exit 0
  fi
  sleep 0.5
done

echo "[PetQuest] Nao foi possivel confirmar a inicializacao. Verifique $LOG_FILE"
exit 1
