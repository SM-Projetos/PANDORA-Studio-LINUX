# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Provedor local (Ollama / LM Studio): aceita o endereço com ou sem /v1 no config e testa/consulta o caminho certo."""
import unittest
from unittest import mock

from pandora.nucleo import llm
from pandora.nucleo.servidor import web


class TestBaseDoProvedorLocal(unittest.TestCase):
    def test_local_completa_v1_quando_falta(self):
        with mock.patch.object(llm, "cfg", return_value={"local_llm_url": "http://127.0.0.1:1234"}):
            self.assertEqual(llm.base_do_provedor("local"), "http://127.0.0.1:1234/v1")
            self.assertEqual(llm.base_do_provedor("local", ""), "http://127.0.0.1:1234/v1")

    def test_local_aceita_v1_barras_e_sem_esquema(self):
        for entrada, esperado in (("http://127.0.0.1:1234/v1", "http://127.0.0.1:1234/v1"),
                                  ("http://127.0.0.1:1234/v1/", "http://127.0.0.1:1234/v1"),
                                  ("127.0.0.1:1234", "http://127.0.0.1:1234/v1"),
                                  ("http://localhost:11434/", "http://localhost:11434/v1")):
            with self.subTest(entrada=entrada), mock.patch.object(llm, "cfg", return_value={"local_llm_url": entrada}):
                self.assertEqual(llm.base_do_provedor("local"), esperado)

    def test_outros_provedores_nao_mudam(self):
        self.assertEqual(llm.base_do_provedor("openai"), "https://api.openai.com/v1")
        self.assertEqual(llm.base_do_provedor("openrouter"), "https://openrouter.ai/api/v1")


class TestTestarLocalEPerguntarApi(unittest.TestCase):
    def test_testar_local_consulta_v1_models_e_lista_modelos(self):
        resp = mock.Mock(ok=True, status_code=200)
        resp.json.return_value = {"data": [{"id": "prism-ml/bonsai-27b"}, {"id": "qwen/qwen2.5-coder-14b"}]}
        with mock.patch.object(llm, "cfg", return_value={"local_llm_url": "http://127.0.0.1:1234",
                                                         "local_modelo": "prism-ml/bonsai-27b"}), \
                mock.patch("requests.get", return_value=resp) as get:
            r = web._testar_servico("local")
        self.assertTrue(r["ok"], r)
        self.assertIn("2 modelos", r["msg"])
        self.assertEqual(get.call_args.args[0], "http://127.0.0.1:1234/v1/models")

    def test_testar_local_resposta_sem_modelos_nao_passa(self):
        resp = mock.Mock(ok=True, status_code=200)
        resp.json.return_value = {"error": "Unexpected endpoint or method. (GET /models)"}
        with mock.patch.object(llm, "cfg", return_value={"local_llm_url": "http://127.0.0.1:1234",
                                                         "local_modelo": "prism-ml/bonsai-27b"}), \
                mock.patch("requests.get", return_value=resp):
            r = web._testar_servico("local")
        self.assertFalse(r["ok"], r)
        self.assertIn("sem nenhum modelo", r["msg"])
        self.assertIn("Unexpected endpoint", r["msg"])

    def test_perguntar_api_usa_v1_chat_completions_no_local(self):
        resp = mock.Mock(ok=True, status_code=200)
        resp.json.return_value = {"choices": [{"message": {"content": '{"ok": true}'}}], "usage": {}}
        with mock.patch.object(llm, "cfg", return_value={"local_llm_url": "http://127.0.0.1:1234",
                                                         "local_modelo": "prism-ml/bonsai-27b"}), \
                mock.patch("requests.post", return_value=resp) as post:
            dados, _ = llm._perguntar_api("local", "prism-ml/bonsai-27b", "oi", {"type": "object"}, None, 30)
        self.assertEqual(dados, {"ok": True})
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:1234/v1/chat/completions")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "prism-ml/bonsai-27b")
        self.assertNotIn("response_format", post.call_args.kwargs["json"])  # LM Studio recusa json_object


if __name__ == "__main__":
    unittest.main()
