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

PYTORCH_CUDA_INDEX = "https://download.pytorch.org/whl/cu128"
VERSOES_TORCH_CUDA = {
    "torch": "2.9.1+cu128",
    "torchvision": "0.24.1+cu128",
    "torchaudio": "2.9.1+cu128",
}


def comandos_instalacao_gpu_nvidia(python_gpu: Path, raiz: Path) -> tuple[list[str], ...]:
    """Comandos reproduzíveis para RTX/NVIDIA Linux; não instala driver nem CUDA do sistema."""
    python_gpu, raiz = Path(python_gpu), Path(raiz)
    requisitos = raiz / "instalador" / "requisitos_gpu_linux.txt"
    if not requisitos.is_file():
        raise FileNotFoundError(f"Arquivo de requisitos GPU Linux não encontrado: {requisitos}")
    prefixo = [str(python_gpu), "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir"]
    return (
        [*prefixo, "--index-url", PYTORCH_CUDA_INDEX,
         "torch==2.9.1", "torchvision==0.24.1", "torchaudio==2.9.1"],
        [*prefixo, "-r", str(requisitos)],
        [*prefixo, "--no-deps", "facenet-pytorch==2.6.0"],
    )


def _versoes_torch(python_gpu: Path) -> dict[str, str | None]:
    import json

    codigo = (
        "import importlib.metadata as m, json; "
        "n=('torch','torchvision','torchaudio'); "
        "r={}; "
        "exec('for p in n:\\n try: r[p]=m.version(p)\\n except m.PackageNotFoundError: r[p]=None'); "
        "print(json.dumps(r))"
    )
    r = subprocess.run([str(python_gpu), "-c", codigo], capture_output=True,
                       text=True, timeout=30)
    if r.returncode:
        raise RuntimeError(f"Não foi possível consultar as versões do PyTorch: {(r.stderr or r.stdout)[-500:]}")
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as e:
        raise RuntimeError("Resposta inválida ao consultar as versões do PyTorch") from e


def instalar_dependencias_gpu_nvidia(python_gpu: Path, raiz: Path) -> None:
    """Instala o stack GPU Linux NVIDIA sem tocar em drivers ou pacotes Python do sistema.

    Um ambiente vazio recebe PyTorch CUDA 12.8. Se encontrar versões parciais ou diferentes,
    interrompe sem desinstalar/substituir pacotes existentes.
    """
    python_gpu = Path(python_gpu)
    if not python_gpu.is_file():
        raise FileNotFoundError(f"Python do ambiente GPU não encontrado: {python_gpu}")
    comandos = comandos_instalacao_gpu_nvidia(python_gpu, Path(raiz))
    versoes = _versoes_torch(python_gpu)
    if all(v is None for v in versoes.values()):
        subprocess.run(comandos[0], check=True)
    elif versoes != VERSOES_TORCH_CUDA:
        raise RuntimeError(
            f"PyTorch já existe, mas não corresponde ao conjunto CUDA validado: {versoes}. "
            "Nada foi removido ou substituído."
        )
    for comando in comandos[1:]:
        subprocess.run(comando, check=True)
    verificar_pacotes_gpu_nvidia(python_gpu)


def verificar_pacotes_gpu_nvidia(python_gpu: Path) -> dict:
    """Confere versões e presença do CUDA Execution Provider; não exige uma GPU ativa."""
    codigo = (
        "import importlib.metadata as m, json, onnxruntime as ort; "
        "print(json.dumps({'torch':m.version('torch'),"
        "'torchvision':m.version('torchvision'),'torchaudio':m.version('torchaudio'),"
        "'onnxruntime_gpu':m.version('onnxruntime-gpu'),"
        "'onnxruntime_cpu':(m.version('onnxruntime') if "
        "any(d.metadata['Name'].lower()=='onnxruntime' for d in m.distributions()) else None),"
        "'provedores':ort.get_available_providers()}))"
    )
    r = subprocess.run([str(python_gpu), "-c", codigo], capture_output=True,
                       text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(f"Falha ao validar PyTorch/ONNX Runtime: {(r.stderr or r.stdout)[-700:]}")
    try:
        dados = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as e:
        raise RuntimeError("Resposta inválida ao validar PyTorch/ONNX Runtime") from e
    if any(dados.get(k) != v for k, v in VERSOES_TORCH_CUDA.items()):
        raise RuntimeError(f"Versões PyTorch inesperadas no ambiente GPU: {dados}")
    if dados.get("onnxruntime_gpu") != "1.26.0" or dados.get("onnxruntime_cpu"):
        raise RuntimeError(f"ONNX Runtime ausente, duplicado ou em versão incompatível: {dados}")
    if "CUDAExecutionProvider" not in dados.get("provedores", []):
        raise RuntimeError(f"ONNX Runtime sem CUDAExecutionProvider: {dados.get('provedores')}")
    return dados


def validar_cuda_nvidia(python_gpu: Path, raiz: Path) -> None:
    """Executa o kernel real da sonda; falha se driver/GPU/CUDA não responderem."""
    sonda = Path(raiz) / "instalador" / "sonda_placa.py"
    if not sonda.is_file():
        raise FileNotFoundError(f"Sonda GPU não encontrada: {sonda}")
    subprocess.run([str(python_gpu), str(sonda)], check=True, timeout=120)
