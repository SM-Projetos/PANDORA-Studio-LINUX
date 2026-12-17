# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Diagnóstico Linux do PANDORA: SOMENTE LEITURA. Não instala, não baixa, não escreve fora da saída opcional.

Uso:  python3 instalador/diagnosticar_linux.py            (imprime JSON na tela)
      python3 instalador/diagnosticar_linux.py --json arquivo.json

O que não fazer aqui (regra do dono): sudo, driver, repositório do sistema, modelo de IA,
chave de API. Nenhum segredo é lido ou impresso — só a presença de config.json é informada.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))


def _cmd(args: list[str], timeout: int = 15) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, errors="replace")
        return (r.stdout or r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _ffmpeg() -> dict:
    exe = shutil.which("ffmpeg") or ""
    enc = _cmd([exe, "-hide_banner", "-encoders"]) if exe else ""
    hw = _cmd([exe, "-hide_banner", "-hwaccels"]) if exe else ""
    return {
        "executavel": exe,
        "versao": _cmd([exe, "-version"]).splitlines()[0] if exe else "",
        "encoders_de_placa": [n for n in ("h264_nvenc", "hevc_nvenc", "h264_amf", "hevc_amf",
                                          "h264_vaapi", "hevc_vaapi", "h264_qsv") if n in enc],
        "hwaccels": [l.strip() for l in hw.splitlines() if l.strip()],
        "libx264": "libx264" in enc,
    }


def _python_gpu() -> Path:
    """Python configurado para os workers GPU, não o Python que executa este diagnóstico."""
    try:
        from pandora.nucleo.config import cfg
        from pandora.nucleo.util import RAIZ
        from pandora.nucleo.plataforma import python_de_ambiente

        padrao = python_de_ambiente(RAIZ / "runtime" / "venv_gpu")
        return Path(cfg().get("python_gpu") or padrao)
    except Exception:
        return RAIZ / "runtime" / "venv_gpu" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _gpu() -> dict:
    out = {"placas": (), "_driver_nvidia": "", "dispositivos": []}
    try:
        from pandora.nucleo.util import placas_do_sistema

        out["placas"] = list(placas_do_sistema())
    except Exception as e:  # diagnóstico nunca derruba por falta de dependência
        out["erro_detectar"] = str(e)[:200]
    out["dispositivos"] = [p.name for p in Path("/dev").glob("nvidia*")] + [p.name for p in Path("/dev/dri").glob("*")] if Path("/dev/dri").is_dir() else [p.name for p in Path("/dev").glob("nvidia*")]
    versao = Path("/proc/driver/nvidia/version")
    if versao.is_file():
        out["_driver_nvidia"] = versao.read_text(errors="replace").splitlines()[0].strip()

    python_gpu = _python_gpu()
    out["python_gpu"] = str(python_gpu)
    out["ambiente_gpu_existe"] = python_gpu.is_file()
    if not python_gpu.is_file():
        out["torch"] = None
        out["cuda_disponivel"] = None
        out["erro_torch"] = "Python do ambiente GPU não encontrado"
        return out

    codigo = (
        "import json, torch; "
        "r={'torch':torch.__version__,'cuda_disponivel':bool(torch.cuda.is_available())}; "
        "r.update({'gpu_nome':torch.cuda.get_device_name(0),"
        "'vram_livre_mb':round(torch.cuda.mem_get_info()[0]/2**20),"
        "'vram_total_mb':round(torch.cuda.mem_get_info()[1]/2**20)} "
        "if torch.cuda.is_available() else {}); "
        "print(json.dumps(r))"
    )
    try:
        r = subprocess.run([str(python_gpu), "-c", codigo], capture_output=True, text=True,
                           timeout=90, errors="replace")
        if r.returncode == 0:
            try:
                out.update(json.loads(r.stdout.strip().splitlines()[-1]))
            except (ValueError, IndexError):
                out["erro_torch"] = "Saída inesperada ao consultar PyTorch no ambiente GPU"
        else:
            out["torch"] = None
            out["cuda_disponivel"] = None
            out["erro_torch"] = (r.stderr or r.stdout or f"processo terminou com código {r.returncode}")[-500:]
    except (OSError, subprocess.TimeoutExpired) as e:
        out["torch"] = None
        out["cuda_disponivel"] = None
        out["erro_torch"] = str(e)[:500]
    return out


def _python() -> dict:
    venv = Path(os.environ.get("PANDORA_DADOS") or RAIZ) / ".venv"
    try:
        from pandora.nucleo.plataforma import python_do_venv

        exe = python_do_venv(Path(os.environ.get("PANDORA_DADOS") or RAIZ))
    except Exception:
        exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python_gpu = _python_gpu()
    return {
        "sistema": sys.executable,
        "versao": platform.python_version(),
        "venv_esperado": str(exe),
        "venv_existe": exe.is_file(),
        "python_gpu_esperado": str(python_gpu),
        "venv_gpu_existe": python_gpu.is_file(),
        "pip_no_sistema": shutil.which("pip3") is not None,
    }

def diagnosticar() -> dict:
    dados = Path(os.environ.get("PANDORA_DADOS") or RAIZ)
    try:
        from pandora.nucleo.util import placas_do_sistema

        placas = list(placas_do_sistema())
    except Exception:
        placas = []
    utilizacao = shutil.disk_usage(dados if dados.is_dir() else RAIZ)
    return {
        "sistema_operacional": {"nome": platform.system(), "versao": platform.version(),
                                "distribuicao": _cmd(["lsb_release", "-ds"]) or "", "kernel": platform.release(),
                                "arquitetura": platform.machine()},
        "sessao": {"display": bool(os.environ.get("DISPLAY")), "wayland": bool(os.environ.get("WAYLAND_DISPLAY")),
                   "tipo": os.environ.get("XDG_SESSION_TYPE", ""), "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "")},
        "python": _python(),
        "node": {"executavel": shutil.which("node") or "", "versao": _cmd(["node", "--version"])},
        "npm": {"executavel": shutil.which("npm") or "", "versao": _cmd(["npm", "--version"])},
        "ffmpeg": _ffmpeg(),
        "gpu": _gpu(),
        "disco": {"pasta_dados": str(dados), "pasta_existe": dados.is_dir(),
                  "livre_gb": round(utilizacao.free / 2**30, 1), "total_gb": round(utilizacao.total / 2**30, 1)},
        "pandora": {"programa": str(RAIZ), "versao": (RAIZ / "VERSAO.txt").read_text(errors="replace").strip(),
                    "config_existe": (RAIZ / "config.json").is_file(), "dados_config_existe": (dados / "config.json").is_file(),
                    "projetos": (dados / "projetos").is_dir(),
                    "porta_gravada": (dados / "cache" / "porta.txt").read_text(errors="replace").strip()
                    if (dados / "cache" / "porta.txt").is_file() else ""},
        "placas": placas,
        "aviso": "Somente leitura: nenhum pacote, driver ou serviço foi alterado.",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Diagnóstico Linux do PANDORA (somente leitura)")
    ap.add_argument("--json", help="grava o JSON neste arquivo em vez de imprimir na tela")
    a = ap.parse_args()
    texto = json.dumps(diagnosticar(), ensure_ascii=False, indent=2)
    if a.json:
        Path(a.json).write_text(texto + "\n", encoding="utf-8")
        print(f"Diagnóstico gravado em {a.json}")
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
