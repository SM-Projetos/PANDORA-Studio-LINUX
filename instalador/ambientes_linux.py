# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Criação segura do ambiente isolado dos workers GPU no Linux.

O PyTorch é instalado neste ambiente, não no Python do sistema nem na .venv principal.
Não usar --system-site-packages: um venv filho não herda os pacotes instalados dentro
do venv que o criou; ele enxerga os pacotes do interpretador-base.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from pandora.nucleo.plataforma import python_de_ambiente


def caminho_python_gpu(raiz: Path) -> Path:
    """Caminho padrão do Python que executa gpu/*.py."""
    return python_de_ambiente(raiz / "runtime" / "venv_gpu", "linux")


def _config_venv(destino: Path) -> dict[str, str]:
    arquivo = destino / "pyvenv.cfg"
    if not arquivo.is_file():
        raise RuntimeError(f"Ambiente Python incompleto: falta {arquivo}")
    valores = {}
    for linha in arquivo.read_text(encoding="utf-8", errors="replace").splitlines():
        chave, separador, valor = linha.partition("=")
        if separador:
            valores[chave.strip().lower()] = valor.strip().lower()
    return valores


def _pip_ok(python: Path) -> bool:
    try:
        r = subprocess.run([str(python), "-m", "pip", "--version"],
                           capture_output=True, text=True, timeout=20)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def garantir_venv_gpu(python_base: Path, destino: Path) -> Path:
    """Cria ou valida o venv GPU sem compartilhar pacotes nem apagar diretórios existentes.

    Se houver uma instalação parcial ou um venv com configuração incompatível, falha
    preservando o conteúdo para inspeção; nunca remove nem recria automaticamente.
    """
    python_base = Path(python_base)
    destino = Path(destino)
    python_gpu = python_de_ambiente(destino, "linux")

    if not python_base.is_file():
        raise FileNotFoundError(f"Python-base não encontrado: {python_base}")

    if destino.exists():
        if not python_gpu.is_file():
            raise RuntimeError(f"A pasta {destino} já existe, mas não contém {python_gpu}; "
                               "nada foi apagado. Inspecione ou escolha outro destino.")
        cfg = _config_venv(destino)
        if cfg.get("include-system-site-packages", "false") != "false":
            raise RuntimeError(f"O ambiente {destino} compartilha pacotes externos; "
                               "para o PANDORA Linux, o ambiente GPU deve ser isolado. "
                               "Nada foi alterado.")
        if not _pip_ok(python_gpu):
            subprocess.run([str(python_gpu), "-m", "ensurepip", "--upgrade"], check=True)
        if not _pip_ok(python_gpu):
            raise RuntimeError(f"pip não está disponível em {python_gpu}; nada foi apagado.")
        return python_gpu

    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(python_base), "-m", "venv", str(destino)], check=True)
    if not python_gpu.is_file():
        raise RuntimeError(f"Python não foi criado no ambiente GPU: {python_gpu}")
    cfg = _config_venv(destino)
    if cfg.get("include-system-site-packages", "false") != "false":
        raise RuntimeError(f"O ambiente GPU foi criado com compartilhamento inesperado: {destino}")
    if not _pip_ok(python_gpu):
        raise RuntimeError(f"pip não foi instalado no ambiente GPU: {python_gpu}")
    return python_gpu
