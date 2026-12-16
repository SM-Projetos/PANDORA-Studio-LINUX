# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Fundação do port para Linux (Etapa 2): detecção de sistema, venv, HWAccel e a conta de núcleos
sem psutil. Só biblioteca padrão — roda em qualquer Python, com ou sem as dependências do estúdio."""
import os
import unittest
from pathlib import Path

from pandora.nucleo import plataforma
from pandora.nucleo.nucleos_cpu import afinidade_atual, mascara_nucleos


class TestPlataforma(unittest.TestCase):
    def test_deteccao_bate_com_o_sistema_real(self):
        self.assertEqual(plataforma.eh_windows(), os.name == "nt")
        self.assertFalse(plataforma.eh_windows() and plataforma.eh_linux())  # nunca os dois ao mesmo tempo

    def test_python_do_venv_por_sistema(self):
        dados = Path("/dados")
        self.assertEqual(plataforma.python_do_venv(dados, "windows"), dados / ".venv" / "Scripts" / "python.exe")
        self.assertEqual(plataforma.python_do_venv(dados, "linux"), dados / ".venv" / "bin" / "python")

    def test_padroes_chrome_e_node(self):
        self.assertIn("win64", plataforma.padroes_chrome_headless("windows")[0])
        self.assertIn("linux64", plataforma.padroes_chrome_headless("linux")[0])
        self.assertEqual(plataforma.nome_node("windows"), "node.exe")
        self.assertEqual(plataforma.nome_node("linux"), "node")

    def test_hwaccel_decode(self):
        self.assertEqual(plataforma.hwaccel_decode("amd", "windows"), "d3d11va")  # Windows como hoje
        self.assertEqual(plataforma.hwaccel_decode("nvidia", "linux"), "cuda")
        self.assertEqual(plataforma.hwaccel_decode("amd", "linux"), "vaapi")
        self.assertEqual(plataforma.hwaccel_decode("intel", "linux"), "vaapi")
        self.assertEqual(plataforma.hwaccel_decode(None, "linux"), "")  # sem placa: CPU explícito de quem chamou
        self.assertEqual(plataforma.hwaccel_decode("nvidia", "outro"), "")


class TestNucleosSemPsutil(unittest.TestCase):
    def test_zero_e_sem_limite_sem_importar_psutil(self):
        self.assertEqual(mascara_nucleos(0), 0)

    def test_mascara_com_logicos_e_fisicos_dados(self):
        self.assertEqual(mascara_nucleos(2, logicos=8, fisicos=4), 0b11110000)

    def test_afinidade_degrada_para_frase_existente(self):
        self.assertIsInstance(afinidade_atual(), str)  # real no Windows; "não lida" sem psutil, nunca inventada


if __name__ == "__main__":
    unittest.main()
