#!/bin/sh
# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
# Abre o PANDORA no Linux: usa o Python do ambiente isolado (.venv) e deixa o próprio PANDORA
# escolher a porta (4330-4339), conferir a instância duplicada e abrir a interface no navegador.
# Não usa privilégios, não instala nada, não mexe em driver, firewall, SELinux ou AppArmor.
set -eu
cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8

PY=$(python3 - <<'PYEOF'
import os
from pathlib import Path
from pandora.nucleo.plataforma import python_do_venv
print(python_do_venv(Path(os.environ.get("PANDORA_DADOS") or Path.cwd())))
PYEOF
)

if [ ! -x "$PY" ]; then
    echo "O PANDORA ainda não foi instalado nesta pasta (falta o ambiente Python .venv)." >&2
    echo "Crie o ambiente com: python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt" >&2
    echo "Depois rode este arquivo de novo." >&2
    exit 1
fi

echo "Abrindo o PANDORA com $PY"
exec "$PY" -m pandora web "$@"
