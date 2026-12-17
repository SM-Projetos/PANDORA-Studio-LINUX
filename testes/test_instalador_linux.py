# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Peças Linux da Etapa 9: diagnóstico somente leitura, launcher e atalho de exemplo."""
import importlib.util
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _diagnosticar_modulo():
    spec = importlib.util.spec_from_file_location("diagnosticar_linux", RAIZ / "instalador" / "diagnosticar_linux.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestDiagnosticoLinux(unittest.TestCase):
    def test_temporarios_nao_tentam_gravar_na_raiz_no_linux(self):
        if os.name != "nt":
            from ferramentas import temporarios

            self.assertFalse(temporarios.ATIVO)

    def test_le_sem_gravar_e_devolve_as_partes(self):
        m = _diagnosticar_modulo()
        dados = m.diagnosticar()
        for chave in ("sistema_operacional", "sessao", "python", "node", "ffmpeg", "gpu", "disco", "pandora", "placas"):
            self.assertIn(chave, dados)
        self.assertIn("Somente leitura", dados["aviso"])
        self.assertTrue(dados["ffmpeg"]["executavel"])  # ffmpeg do sistema existe no host de referência
        self.assertTrue(dados["ffmpeg"]["libx264"] or "h264_nvenc" in dados["ffmpeg"]["encoders_de_placa"])
        self.assertIsInstance(dados["gpu"]["placas"], list)
        self.assertIn("python_gpu_esperado", dados["python"])
        self.assertIn("venv_gpu_existe", dados["python"])

    def test_consulta_torch_no_python_gpu_configurado(self):
        m = _diagnosticar_modulo()
        with tempfile.TemporaryDirectory() as d:
            python_gpu = Path(d) / "bin" / "python"
            python_gpu.parent.mkdir()
            python_gpu.write_text("executável simulado", encoding="utf-8")
            resposta = mock.Mock(
                returncode=0,
                stdout='{"torch":"2.9.1+cu128","cuda_disponivel":true,"gpu_nome":"RTX 3060"}',
                stderr="",
            )
            with mock.patch.object(m, "_python_gpu", return_value=python_gpu), \
                 mock.patch.object(m.subprocess, "run", return_value=resposta) as executar:
                dados = m._gpu()
            self.assertEqual(executar.call_args.args[0][0], str(python_gpu))
            self.assertEqual(dados["torch"], "2.9.1+cu128")
            self.assertTrue(dados["cuda_disponivel"])
            self.assertEqual(dados["gpu_nome"], "RTX 3060")

    def test_sem_chaves_de_api_no_diagnostico(self):
        m = _diagnosticar_modulo()
        texto = (RAIZ / "instalador" / "diagnosticar_linux.py").read_text(encoding="utf-8")
        self.assertNotIn("api_key", texto)
        self.assertNotIn("sk-", texto)
        self.assertIn("Nenhum segredo", texto)


class TestLauncherLinux(unittest.TestCase):
    def test_launcher_sem_privilegio_e_com_fallback(self):
        texto = (RAIZ / "ABRIR_PANDORA.sh").read_text(encoding="utf-8")
        self.assertNotIn("sudo", texto)
        self.assertNotIn("--no-sandbox", texto)
        self.assertIn("-m pandora web", texto)
        self.assertIn("python_do_venv", texto)
        self.assertIn("exit 1", texto)  # erro claro quando não há venv

    def test_desktop_e_exemplo(self):
        texto = (RAIZ / "instalador" / "pandora.desktop").read_text(encoding="utf-8")
        self.assertIn("[Desktop Entry]", texto)
        self.assertIn("Exec=", texto)
        self.assertIn("ajuste", texto)  # não instala sozinho

    def test_verificacao_do_host_e_segura(self):
        texto = (RAIZ / "testes" / "verificar_host_linux.sh").read_text(encoding="utf-8")
        self.assertNotIn("sudo", texto)
        self.assertNotIn("--no-sandbox", texto)
        self.assertIn("PANDORA_DADOS", texto)
        self.assertIn("diagnosticar_linux.py", texto)
        self.assertIn("captura_ok", texto)

    def test_instalador_gpu_linux_e_interativo_e_nao_altera_driver(self):
        texto = (RAIZ / "instalador" / "instalar_gpu_linux.py").read_text(encoding="utf-8")
        self.assertIn("Continuar? [s/N]", texto)
        self.assertIn("garantir_venv_gpu", texto)
        self.assertIn("instalar_dependencias_gpu_nvidia", texto)
        self.assertIn("validar_cuda_nvidia", texto)
        self.assertNotIn("sudo", texto)
        self.assertNotIn("apt-get", texto)
        self.assertNotIn("nvidia-driver", texto)

    def test_guia_linux_presente(self):
        texto = (RAIZ / "INSTALAR-LINUX.md").read_text(encoding="utf-8")
        self.assertIn("sudo pip", texto)
        self.assertIn("ffmpeg_exe", texto)
        self.assertIn("diagnosticar_linux.py", texto)


if __name__ == "__main__":
    unittest.main()
