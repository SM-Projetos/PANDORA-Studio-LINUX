# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Testes do ambiente isolado dos workers GPU no Linux."""
import sys
import tempfile
import unittest
from pathlib import Path

from instalador.ambientes_linux import caminho_python_gpu, garantir_venv_gpu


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


if __name__ == "__main__":
    unittest.main()
