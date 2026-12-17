# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Testes do ambiente isolado dos workers GPU no Linux."""
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from instalador.ambientes_linux import (
    PYTORCH_CUDA_INDEX,
    VERSOES_TORCH_CUDA,
    caminho_python_gpu,
    comandos_instalacao_gpu_nvidia,
    garantir_venv_gpu,
    instalar_dependencias_gpu_nvidia,
)


class TestAmbienteGpuLinux(unittest.TestCase):
    def test_caminho_padrao(self):
        raiz = Path("/opt/pandora")
        self.assertEqual(caminho_python_gpu(raiz),
                         raiz / "runtime" / "venv_gpu" / "bin" / "python")

    def test_cria_venv_isolado_com_pip(self):
        with tempfile.TemporaryDirectory() as d:
            destino = Path(d) / "runtime" / "venv_gpu"
            python = garantir_venv_gpu(Path(sys.executable), destino)
            self.assertTrue(python.is_file())
            cfg = (destino / "pyvenv.cfg").read_text(encoding="utf-8")
            self.assertIn("include-system-site-packages = false", cfg.lower())

            import subprocess
            r = subprocess.run([str(python), "-m", "pip", "--version"],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 0, r.stderr)

            # Repetir é idempotente: valida e reutiliza o ambiente existente.
            self.assertEqual(garantir_venv_gpu(Path(sys.executable), destino), python)

    def test_nao_apaga_diretorio_parcial(self):
        with tempfile.TemporaryDirectory() as d:
            destino = Path(d) / "venv_gpu"
            destino.mkdir()
            sentinela = destino / "nao_apagar.txt"
            sentinela.write_text("dados existentes", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "já existe"):
                garantir_venv_gpu(Path(sys.executable), destino)
            self.assertEqual(sentinela.read_text(encoding="utf-8"), "dados existentes")

    def test_recusa_venv_com_pacotes_compartilhados_sem_apagar(self):
        with tempfile.TemporaryDirectory() as d:
            destino = Path(d) / "venv_gpu"
            (destino / "bin").mkdir(parents=True)
            (destino / "bin" / "python").write_text("não executar", encoding="utf-8")
            (destino / "pyvenv.cfg").write_text(
                "home = /usr/bin\ninclude-system-site-packages = true\n", encoding="utf-8")
            sentinela = destino / "preservar.txt"
            sentinela.write_text("preservar", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "compartilha pacotes"):
                garantir_venv_gpu(Path(sys.executable), destino)
            self.assertTrue(sentinela.is_file())

    def test_python_base_inexistente_falha_antes_de_criar(self):
        with tempfile.TemporaryDirectory() as d:
            destino = Path(d) / "venv_gpu"
            with self.assertRaises(FileNotFoundError):
                garantir_venv_gpu(Path(d) / "python-inexistente", destino)
            self.assertFalse(destino.exists())

    def test_comandos_gpu_nvidia_sao_pulados_e_sem_driver_do_sistema(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            requisitos = raiz / "instalador" / "requisitos_gpu_linux.txt"
            requisitos.parent.mkdir()
            requisitos.write_text("onnxruntime-gpu==1.26.0\\n", encoding="utf-8")
            comandos = comandos_instalacao_gpu_nvidia(Path("/tmp/venv_gpu/bin/python"), raiz)
            self.assertEqual(len(comandos), 3)
            self.assertIn("--index-url", comandos[0])
            self.assertIn(PYTORCH_CUDA_INDEX, comandos[0])
            self.assertIn("torch==2.9.1", comandos[0])
            self.assertIn("torchvision==0.24.1", comandos[0])
            self.assertIn("torchaudio==2.9.1", comandos[0])
            self.assertIn(str(requisitos), comandos[1])
            self.assertIn("--no-deps", comandos[2])
            self.assertIn("facenet-pytorch==2.6.0", comandos[2])
            self.assertFalse(any("sudo" in parte or "apt" in parte for cmd in comandos for parte in cmd))

    def test_instalacao_nova_usa_cuda_128_e_requisitos_linux(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            requisitos = raiz / "instalador" / "requisitos_gpu_linux.txt"
            requisitos.parent.mkdir()
            requisitos.write_text("-r requisitos_gpu.txt\\n", encoding="utf-8")
            with (
                mock.patch("instalador.ambientes_linux._versoes_torch",
                           return_value={"torch": None, "torchvision": None, "torchaudio": None}),
                mock.patch("instalador.ambientes_linux.subprocess.run") as executar,
                mock.patch("instalador.ambientes_linux.verificar_pacotes_gpu_nvidia", return_value={}),
            ):
                instalar_dependencias_gpu_nvidia(Path(sys.executable), raiz)
            self.assertEqual(executar.call_count, 3)
            comando_torch = executar.call_args_list[0].args[0]
            self.assertIn(PYTORCH_CUDA_INDEX, comando_torch)
            self.assertIn("torch==2.9.1", comando_torch)
            self.assertIn(str(requisitos), executar.call_args_list[1].args[0])
            self.assertIn("facenet-pytorch==2.6.0", executar.call_args_list[2].args[0])

    def test_instalacao_recusa_torch_incompativel_sem_substituir(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            requisitos = raiz / "instalador" / "requisitos_gpu_linux.txt"
            requisitos.parent.mkdir()
            requisitos.write_text("-r requisitos_gpu.txt\\n", encoding="utf-8")
            python = Path(sys.executable)
            with (
                mock.patch("instalador.ambientes_linux._versoes_torch",
                           return_value={"torch": "2.9.1+cpu", "torchvision": None, "torchaudio": None}),
                mock.patch("instalador.ambientes_linux.subprocess.run") as executar,
            ):
                with self.assertRaisesRegex(RuntimeError, "não corresponde"):
                    instalar_dependencias_gpu_nvidia(python, raiz)
            executar.assert_not_called()

    def test_instalacao_reutiliza_torch_cuda_ja_correto(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            requisitos = raiz / "instalador" / "requisitos_gpu_linux.txt"
            requisitos.parent.mkdir()
            requisitos.write_text("-r requisitos_gpu.txt\\n", encoding="utf-8")
            with (
                mock.patch("instalador.ambientes_linux._versoes_torch",
                           return_value=dict(VERSOES_TORCH_CUDA)),
                mock.patch("instalador.ambientes_linux.subprocess.run") as executar,
                mock.patch("instalador.ambientes_linux.verificar_pacotes_gpu_nvidia", return_value={}),
            ):
                instalar_dependencias_gpu_nvidia(Path(sys.executable), raiz)
            self.assertEqual(executar.call_count, 2)
            self.assertIn(str(requisitos), executar.call_args_list[0].args[0])
            self.assertIn("facenet-pytorch==2.6.0", executar.call_args_list[1].args[0])


if __name__ == "__main__":
    unittest.main()
