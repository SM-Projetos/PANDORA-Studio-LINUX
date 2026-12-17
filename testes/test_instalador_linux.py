# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Peças Linux da Etapa 9: diagnóstico somente leitura, launcher e atalho de exemplo."""
import importlib.util
import os
import unittest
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

    def test_guia_linux_presente(self):
        texto = (RAIZ / "INSTALAR-LINUX.md").read_text(encoding="utf-8")
        self.assertIn("sudo pip", texto)
        self.assertIn("ffmpeg_exe", texto)
        self.assertIn("diagnosticar_linux.py", texto)


if __name__ == "__main__":
    unittest.main()
