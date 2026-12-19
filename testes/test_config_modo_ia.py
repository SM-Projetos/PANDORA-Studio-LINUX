# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""Escolher IAs na tela Inteligência (ou em "Usar outra IA e continuar") desliga o modo antigo
"A IA conectada escreve" (modelo_roteiro/direcao/avaliacao = agente), senão a escolha salva é ignorada."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pandora.nucleo import config_tela
from pandora.nucleo.llm import PRESETS, cadeia_da_area


class TestModoIaGuiaEEscolhaDasIas(unittest.TestCase):
    def _gravar(self, inicial, pedido):
        with tempfile.TemporaryDirectory() as pasta:
            arq = Path(pasta) / "config.json"
            arq.write_text(json.dumps(inicial), encoding="utf-8")
            config_tela._gravar_travado(pedido, arq, PRESETS,
                                        lambda _arq, dados: arq.write_text(json.dumps(dados), encoding="utf-8"))
            return json.loads(arq.read_text(encoding="utf-8"))

    def test_lista_ia_salva_desliga_agente_dos_campos_antigos(self):
        inicial = {"modelo_llm": "sonnet", "modelo_roteiro": "agente", "modelo_direcao": "agente", "modelo_avaliacao": "agente"}
        pedido = {"ia_preset": "personalizado", "ia_escrita": ["opencode", "claude"], "ia_direcao": ["opencode", "claude"]}
        out = self._gravar(inicial, pedido)
        self.assertEqual([out["modelo_roteiro"], out["modelo_direcao"], out["modelo_avaliacao"]], ["", "", ""])
        self.assertEqual(out["ia_escrita"], ["opencode", "claude"])
        with mock.patch("pandora.nucleo.llm.cfg", return_value=out):
            self.assertIn("opencode", cadeia_da_area("escrita"))
            self.assertEqual(cadeia_da_area("escrita")[0], "opencode")

    def test_preset_tambem_desliga_o_modo_agente(self):
        inicial = {"modelo_roteiro": "agente", "modelo_direcao": "agente", "modelo_avaliacao": "agente"}
        out = self._gravar(inicial, {"ia_preset": "tudo_claude"})
        self.assertEqual([out["modelo_roteiro"], out["modelo_direcao"], out["modelo_avaliacao"]], ["", "", ""])
        for area, lista in PRESETS["tudo_claude"].items():
            self.assertEqual(out[f"ia_{area}"], lista)

    def test_ligar_o_modo_agente_pelo_toggle_continua_valendo(self):
        inicial = {"modelo_llm": "sonnet", "ia_escrita": ["opencode", "claude"]}
        pedido = {"modelo_roteiro": "agente", "modelo_direcao": "agente", "modelo_avaliacao": "agente"}
        out = self._gravar(inicial, pedido)
        self.assertEqual(out["modelo_roteiro"], "agente")
        with mock.patch("pandora.nucleo.llm.cfg", return_value=out):
            self.assertEqual(cadeia_da_area("escrita")[0], "agente")


if __name__ == "__main__":
    unittest.main()
