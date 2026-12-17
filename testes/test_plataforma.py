# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Fundação do port para Linux (Etapa 2): detecção de sistema, venv, HWAccel e a conta de núcleos
sem psutil. Só biblioteca padrão — roda em qualquer Python, com ou sem as dependências do estúdio."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        gpu = dados / "runtime" / "venv_gpu"
        self.assertEqual(plataforma.python_de_ambiente(gpu, "windows"), gpu / "Scripts" / "python.exe")
        self.assertEqual(plataforma.python_de_ambiente(gpu, "linux"), gpu / "bin" / "python")

    def test_padroes_chrome_e_node(self):
        self.assertIn("win64", plataforma.padroes_chrome_headless("windows")[0])
        self.assertIn("linux64", plataforma.padroes_chrome_headless("linux")[0])
        self.assertEqual(plataforma.nome_node("windows"), "node.exe")
        self.assertEqual(plataforma.nome_node("linux"), "node")

    def test_provedor_onnx_por_sistema_e_gpu(self):
        self.assertEqual(plataforma.provedor_onnx("nvidia", "windows"), "DmlExecutionProvider")
        self.assertEqual(plataforma.provedor_onnx("nvidia", "linux"), "CUDAExecutionProvider")
        self.assertEqual(plataforma.provedor_onnx("amd", "linux"), "")
        self.assertEqual(plataforma.provedor_onnx("intel", "linux"), "")
        self.assertEqual(plataforma.provedor_onnx(None, "linux"), "")

    def test_hwaccel_decode(self):
        self.assertEqual(plataforma.hwaccel_decode("amd", "windows"), "d3d11va")  # Windows como hoje
        self.assertEqual(plataforma.hwaccel_decode("nvidia", "linux"), "cuda")
        self.assertEqual(plataforma.hwaccel_decode("amd", "linux"), "vaapi")
        self.assertEqual(plataforma.hwaccel_decode("intel", "linux"), "vaapi")
        self.assertEqual(plataforma.hwaccel_decode(None, "linux"), "")  # sem placa: CPU explícito de quem chamou
        self.assertEqual(plataforma.hwaccel_decode("nvidia", "outro"), "")


class TestConfigGpu(unittest.TestCase):
    def test_python_gpu_padrao_respeita_o_sistema(self):
        from pandora.nucleo import config, util

        esperado = plataforma.python_de_ambiente(util.RAIZ / "runtime" / "venv_gpu")
        self.assertEqual(Path(config.PADRAO["python_gpu"]), esperado)


class TestNucleosSemPsutil(unittest.TestCase):
    def test_zero_e_sem_limite_sem_importar_psutil(self):
        self.assertEqual(mascara_nucleos(0), 0)

    def test_mascara_com_logicos_e_fisicos_dados(self):
        self.assertEqual(mascara_nucleos(2, logicos=8, fisicos=4), 0b11110000)

    def test_afinidade_degrada_para_frase_existente(self):
        self.assertIsInstance(afinidade_atual(), str)  # real no Windows; "não lida" sem psutil, nunca inventada


class TestFfmpegNoLinux(unittest.TestCase):
    def test_encoders_reais_do_ffmpeg_empacotado(self):
        from pandora.nucleo.util import encoders_do_ffmpeg

        encoders = encoders_do_ffmpeg()
        self.assertIn("libx264", encoders)
        self.assertIn("aac", encoders)
        if not (os.name == "nt" or plataforma.eh_windows()):
            self.assertNotIn("h264_nvenc", encoders)  # constatado: imageio-ffmpeg Linux não traz GPU

    def test_codificador_sem_encoder_falha_com_motivo(self):
        from pandora.nucleo.util import ErroGPU, codificador

        with mock.patch.dict(os.environ, {"PANDORA_PLACA": "nvidia"}), self.assertRaises(ErroGPU) as e:
            codificador()
        self.assertIn("não oferece h264_nvenc", str(e.exception))

    def test_config_pode_apontar_ffmpeg_com_placa(self):
        from pandora.nucleo import config, util

        if not Path("/usr/bin/ffmpeg").is_file():
            self.skipTest("sem FFmpeg de sistema neste ambiente")
        util.encoders_do_ffmpeg.cache_clear()  # a consulta anterior pode ter sido com o FFmpeg empacotado
        with mock.patch.object(config, "cfg", return_value={"ffmpeg_exe": "/usr/bin/ffmpeg"}):
            self.assertEqual(util.ffmpeg_exe(), "/usr/bin/ffmpeg")
            self.assertIn("h264_nvenc", util.encoders_do_ffmpeg())
        util.encoders_do_ffmpeg.cache_clear()

    def test_hwaccel_por_placa_e_sistema(self):
        self.assertEqual(plataforma.hwaccel_decode("nvidia", "linux"), "cuda")
        self.assertEqual(plataforma.hwaccel_output("nvidia", "linux"), "")
        self.assertEqual(plataforma.hwaccel_decode("amd", "linux"), "vaapi")
        self.assertEqual(plataforma.hwaccel_output("amd", "windows"), "d3d11")
        self.assertEqual(plataforma.hwaccel_decode(None, "linux"), "")

    def test_env_gpu_manda_hwaccel_ao_worker(self):
        from pandora.nucleo import util

        with mock.patch.dict(os.environ, {"PANDORA_PLACA": "nvidia"}), \
             mock.patch.object(util, "codificador", return_value=["-c:v", "h264_nvenc"]):
            self.assertEqual(util._env_gpu()["PANDORA_HWACCEL"], "cuda")

    def test_deteccao_de_placa_por_sistema(self):
        from pandora.nucleo import util

        with mock.patch.object(util, "_placas_windows", return_value=("Placa Windows",)), \
             mock.patch.object(util, "_placas_linux", return_value=("Placa Linux",)):
            with mock.patch.object(util.os, "name", "nt"):
                self.assertEqual(util.placas_do_sistema(), ("Placa Windows",))
            with mock.patch.object(util.os, "name", "posix"):
                self.assertEqual(util.placas_do_sistema(), ("Placa Linux",))

    def test_render_worker_sem_d3d11_literal(self):
        arquivo = Path(__file__).resolve().parents[1] / "gpu" / "render_gpu.py"
        texto = arquivo.read_text(encoding="utf-8")
        self.assertNotIn('"-hwaccel", "d3d11va"', texto)
        self.assertIn("PANDORA_HWACCEL", texto)
        self.assertEqual(texto.count("if HWACCEL else []"), 3)  # os 3 pontos de decode

    def test_extracao_detector_rejeita_arquivo_antigo_apos_falha_ffmpeg(self):
        from pandora.nucleo.producao import render

        with tempfile.TemporaryDirectory() as pasta:
            video = Path(pasta) / "entrada.mp4"
            destino = Path(pasta) / "quadro.jpg"
            video.write_bytes(b"video")
            destino.write_bytes(b"quadro antigo")
            falha = __import__("subprocess").CompletedProcess([], 1, b"", b"erro ffmpeg")
            with mock.patch.object(render, "ffmpeg_curto", return_value=falha):
                self.assertFalse(render._extrair_quadro_video_cabeca(video, destino, 4.0, "cuda"))
            self.assertFalse(destino.exists())

    def test_extracao_detector_exige_codigo_zero_e_arquivo(self):
        from pandora.nucleo.producao import render

        with tempfile.TemporaryDirectory() as pasta:
            video = Path(pasta) / "entrada.mp4"
            destino = Path(pasta) / "quadro.jpg"
            video.write_bytes(b"video")
            def ffmpeg_ok(cmd):
                destino.write_bytes(b"novo quadro")
                return __import__("subprocess").CompletedProcess(cmd, 0, b"", b"")
            with mock.patch.object(render, "ffmpeg_curto", side_effect=ffmpeg_ok):
                self.assertTrue(render._extrair_quadro_video_cabeca(video, destino, 4.0, "cuda"))
            self.assertEqual(destino.read_bytes(), b"novo quadro")

    def test_extracao_de_quadro_para_detector_respeita_hwaccel_do_sistema(self):
        arquivo = Path(__file__).resolve().parents[1] / "pandora" / "nucleo" / "producao" / "render.py"
        texto = arquivo.read_text(encoding="utf-8")
        self.assertIn("acel = hwaccel_decode(placa())", texto)
        self.assertIn('*(["-hwaccel", acel] if acel else [])', texto)
        self.assertNotIn('"-hwaccel", "d3d11va"', texto)


class TestDetectorCabecasLinux(unittest.TestCase):
    def test_detector_usa_provedor_cuda_sem_fallback_cpu(self):
        arquivo = Path(__file__).resolve().parents[1] / "gpu" / "cabecas_gpu.py"
        texto = arquivo.read_text(encoding="utf-8")
        self.assertIn("provedor_onnx", texto)
        self.assertIn("PANDORA_PLACA", texto)
        self.assertIn("CUDAExecutionProvider", texto)
        self.assertIn("session.disable_cpu_ep_fallback", texto)
        self.assertLess(texto.index("import torch"), texto.index("import onnxruntime"))


class TestDetectorMetadados(unittest.TestCase):
    def test_saida_registra_provedor_real_sem_fixar_directml(self):
        arquivo = Path(__file__).resolve().parents[1] / "gpu" / "cabecas_gpu.py"
        texto = arquivo.read_text(encoding="utf-8")
        self.assertIn('"provedor": PROVEDOR', texto)
        self.assertNotIn('"modelo": "opencv_zoo YuNet 2023mar + NanoDet-Plus 2022nov (DirectML)"', texto)


class TestMotorHtmlNoLinux(unittest.TestCase):
    """Resolução de executáveis com arquivos sintéticos — sem baixar nem executar navegador."""

    def test_chrome_encontra_headless_shell_linux64(self):
        from pandora.nucleo.motion import motor_html

        with tempfile.TemporaryDirectory() as d:
            exe = (Path(d) / "ms-playwright" / "chromium_headless_shell-1255" /
                   "chrome-headless-shell-linux64" / "chrome-headless-shell")
            exe.parent.mkdir(parents=True)
            exe.write_text("binário sintético")
            with mock.patch.object(motor_html, "RUNTIME", Path(d)), \
                 mock.patch.object(motor_html, "cfg", return_value={}), \
                 mock.patch.dict(os.environ, {"XDG_CACHE_HOME": str(Path(d) / "cache")}):
                self.assertEqual(motor_html.chrome(), str(exe))

    def test_node_encontra_bin_do_runtime_no_linux(self):
        from pandora.nucleo.motion import motor_html

        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "node" / "bin" / "node"
            exe.parent.mkdir(parents=True)
            exe.write_text("binário sintético")
            with mock.patch.object(motor_html, "RUNTIME", Path(d)), \
                 mock.patch.object(motor_html, "cfg", return_value={}), \
                 mock.patch("shutil.which", return_value=None):
                self.assertEqual(motor_html.node(), str(exe))

    def test_mjs_sem_d3d11_forcado_no_linux_e_sem_no_sandbox(self):
        raiz = Path(__file__).resolve().parents[1] / "motor_html"
        for nome in ("render.mjs", "animado.mjs"):
            texto = (raiz / nome).read_text(encoding="utf-8")
            self.assertIn('so !== "linux"', texto, nome)
            self.assertIn("--use-angle=d3d11", texto, nome)  # Windows preservado
            self.assertNotIn("--no-sandbox", texto, nome)  # nunca desarma a segurança


class TestJanelaNoLinux(unittest.TestCase):
    def test_sem_chromium_usa_navegador_padrao(self):
        from pandora.nucleo.servidor import web

        with mock.patch.object(web.shutil, "which", return_value=None), \
             mock.patch.object(web, "webbrowser") as navegador, \
             mock.patch.object(web, "cfg", return_value={}):
            web.abrir_janela("http://127.0.0.1:4330/")
        navegador.open.assert_called_once_with("http://127.0.0.1:4330/")

    def test_com_chromium_no_path_abre_modo_app(self):
        from pandora.nucleo.servidor import web

        with mock.patch.object(web.shutil, "which", side_effect=lambda n: "/usr/bin/chromium" if n == "chromium" else None), \
             mock.patch.object(web.subprocess, "Popen") as popen, \
             mock.patch.object(web, "cfg", return_value={}):
            web.abrir_janela("http://127.0.0.1:4330/")
        args = popen.call_args.args[0]
        self.assertEqual(args[0], "/usr/bin/chromium")
        self.assertIn("--app=http://127.0.0.1:4330/", args)

    def test_windows_mantem_candidatos_de_caminho_absoluto(self):
        self.assertEqual(plataforma.nomes_navegador_app("windows"), ())  # ramo Windows fica em web.NAVEGADORES_APP
        self.assertIn("google-chrome", plataforma.nomes_navegador_app("linux"))


class TestDownloadsNoServidor(unittest.TestCase):
    def test_pasta_downloads_sem_winreg_no_linux(self):
        # importar o web puxa o servidor inteiro; no Linux ele precisa importar (antes: winreg sem guarda)
        from pandora.nucleo.servidor import web

        self.assertEqual(web.pasta_downloads(), Path.home() / "Downloads")
        self.assertEqual(web.coletar_downloads(), 0)  # thread do vigia pode rodar sem morrer


if __name__ == "__main__":
    unittest.main()
