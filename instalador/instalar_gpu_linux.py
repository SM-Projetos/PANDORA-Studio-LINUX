#!/usr/bin/env python3
# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Instala o ambiente GPU NVIDIA no Linux; não altera driver nem pacotes do sistema."""
from __future__ import annotations

import platform
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))


def main() -> int:
    if not sys.platform.startswith("linux"):
        print("Este instalador é exclusivo do Linux.")
        return 1
    if platform.machine().lower() not in ("x86_64", "amd64"):
        print("Este conjunto CUDA foi preparado para Linux x86_64.")
        return 1
    if not (3, 11) <= sys.version_info[:2] < (3, 15):
        print(f"Python {platform.python_version()} não está na faixa validada (3.11–3.14).")
        return 1

    try:
        from pandora.nucleo.config import cfg
        from pandora.nucleo.util import escolher_placa, placas_do_sistema
        from instalador.ambientes_linux import (
            garantir_venv_gpu,
            instalar_dependencias_gpu_nvidia,
            validar_cuda_nvidia,
        )

        placas = placas_do_sistema()
        if escolher_placa(placas) != "nvidia":
            print("Nenhuma GPU NVIDIA foi detectada. Nenhum ambiente foi criado ou alterado.")
            if placas:
                print("Placas detectadas: " + ", ".join(placas))
            return 1

        configurado = Path(cfg().get("python_gpu") or (RAIZ / "runtime" / "venv_gpu" / "bin" / "python")).expanduser()
        python_gpu = configurado if configurado.is_absolute() else RAIZ / configurado
        if python_gpu.name != "python" or python_gpu.parent.name != "bin":
            print(f"Caminho python_gpu não é um venv Linux padrão: {python_gpu}")
            return 1
        destino = python_gpu.parent.parent
        python_base = Path(getattr(sys, "_base_executable", sys.executable))
        if not python_base.is_file():
            python_base = Path(sys.executable)

        print("GPU detectada: " + ", ".join(placas))
        print(f"Ambiente: {destino}")
        print("Serão instalados PyTorch CUDA 12.8, ONNX Runtime GPU e dependências do PANDORA.")
        print("O download pode ocupar alguns GB. Nenhum driver, pacote global ou configuração do sistema será alterado.")
        if input("Continuar? [s/N] ").strip().lower() not in ("s", "sim"):
            print("Cancelado. Nenhuma instalação foi iniciada.")
            return 0

        python_gpu = garantir_venv_gpu(python_base, destino)
        instalar_dependencias_gpu_nvidia(python_gpu, RAIZ)
        validar_cuda_nvidia(python_gpu, RAIZ)
        print("Ambiente GPU instalado. PyTorch executou o teste CUDA na placa NVIDIA.")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"Falha no comando de instalação/validação (código {e.returncode}).")
        print("O ambiente foi preservado para inspeção; nenhuma limpeza automática foi feita.")
        return 1
    except Exception as e:
        print(f"Falha na instalação GPU: {str(e)[:700]}")
        print("Nenhum driver ou pacote Python global foi alterado.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
