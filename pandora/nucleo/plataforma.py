# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""O que muda entre Windows e Linux, num lugar só (port para Linux, Etapa 2 do AGENTS-PORT-LINUX.md).

Só biblioteca padrão e só funções puras: quem chama decide o que fazer com a resposta (e falha claro
quando o recurso não existe). Nada aqui declara suporte: padrão de pasta de navegador é hipótese a
confirmar com execução real na Etapa 4, e HWAccel de decode só vale depois do teste da Etapa 6.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def eh_windows() -> bool:
    return os.name == "nt"


def eh_linux() -> bool:
    return sys.platform.startswith("linux")


def _sistema(sistema: str | None) -> str:
    """Nome normalizado testável: 'windows', 'linux' ou 'outro' (a detecção real é a de cima)."""
    if sistema is None:
        return "windows" if eh_windows() else "linux" if eh_linux() else "outro"
    return sistema


def diretorio_scripts(dados: Path, sistema: str | None = None) -> Path:
    """Pasta dos executáveis do venv: `Scripts` no Windows, `bin` no Linux/Unix."""
    return dados / ".venv" / ("Scripts" if _sistema(sistema) == "windows" else "bin")


def python_de_ambiente(ambiente: Path, sistema: str | None = None) -> Path:
    """Executável Python dentro de uma pasta de ambiente virtual já definida."""
    return ambiente / ("Scripts" if _sistema(sistema) == "windows" else "bin") / (
        "python.exe" if _sistema(sistema) == "windows" else "python"
    )


def python_do_venv(dados: Path, sistema: str | None = None) -> Path:
    """O Python do ambiente principal do PANDORA, em `.venv`."""
    return python_de_ambiente(dados / ".venv", sistema)


def padroes_chrome_headless(sistema: str | None = None) -> tuple[str, ...]:
    """Globs (relativos à base do ms-playwright) do Chrome sem janela de cada sistema.

    O do Windows é o que o instalador atual baixa. O do Linux segue o mesmo desenho do Playwright
    (`chrome-headless-shell-linux64/`) e é hipótese até a Etapa 4 baixar/abrir um de verdade."""
    if _sistema(sistema) == "windows":
        return ("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe",)
    return ("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell",)


def nome_node(sistema: str | None = None) -> str:
    return "node.exe" if _sistema(sistema) == "windows" else "node"


def nomes_navegador_app(sistema: str | None = None) -> tuple[str, ...]:
    """ executáveis procurados no PATH para abrir a interface em modo aplicativo (sem barra de endereço).
    No Windows os caminhos absolutos ficam no chamador (`web.NAVEGADORES_APP`), preservados como estão."""
    if _sistema(sistema) == "windows":
        return ()
    return ("google-chrome", "chromium", "chromium-browser", "brave-browser", "microsoft-edge")


def provedor_onnx(placa: str | None, sistema: str | None = None) -> str:
    """Provedor do ONNX Runtime para detecção de cabeças, sem fallback silencioso para CPU.

    DirectML permanece no Windows. No Linux, somente NVIDIA tem trilha CUDA definida;
    AMD/Intel ficam sem provedor até validação de hardware e backend próprios.
    """
    s = _sistema(sistema)
    if s == "windows":
        return "DmlExecutionProvider"
    if s == "linux" and placa == "nvidia":
        return "CUDAExecutionProvider"
    return ""


def hwaccel_output(placa: str | None, sistema: str | None = None) -> str:
    """Formato de saída do decodificador na GPU: só o Windows pede `d3d11`. No Linux o FFmpeg já entrega
    o formato da placa (NV12/VAAPI); pedir `d3d11` ali é erro."""
    return "d3d11" if hwaccel_decode(placa, sistema) == "d3d11va" else ""


def hwaccel_decode(placa: str | None, sistema: str | None = None) -> str:
    """Decode de vídeo na placa, por sistema: `d3d11va` no Windows (como hoje), `cuda` (NVIDIA) ou
    `vaapi` (AMD/Intel) no Linux. `""` = sem HWAccel (quem chamou trata como CPU explícito, com aviso).
    Não presumir AMD no Linux: quem decide é o teste de encoder/decode da Etapa 6, não esta tabela."""
    s = _sistema(sistema)
    if s == "windows":
        return "d3d11va"
    if s == "linux" and placa == "nvidia":
        return "cuda"
    if s == "linux" and placa in ("amd", "intel"):
        return "vaapi"
    return ""
