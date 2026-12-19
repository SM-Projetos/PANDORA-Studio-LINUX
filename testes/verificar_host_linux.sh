#!/bin/sh
# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
# Verificação de aceitação no host Linux REAL (Etapas 2-4 do AGENTS-PORT-LINUX.md).
#
# Rode FORA do sandbox, na pasta do repositório:
#     sh testes/verificar_host_linux.sh > /tmp/verificacao_host.txt 2>&1
#
# Depois me entregue o arquivo /tmp/verificacao_host.txt (ou cole a saída).
# Não instala nada, não usa privilégios, não baixa nada, não toca em projetos reais:
# tudo usa um PANDORA_DADOS temporário.
set -u
cd "$(dirname "$0")/.." || exit 1
RAIZ=$(pwd)
DADOS=$(mktemp -d /tmp/pandora_verificacao.XXXXXX)
PY=${PY:-}
[ -n "$PY" ] || PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
printf 'python escolhido: %s\n' "$PY"
export PANDORA_DADOS="$DADOS"
export PYTHONIOENCODING=utf-8

linha() { printf '\n===== %s =====\n' "$1"; }

linha "1. IDENTIFICAÇÃO"
printf 'data: '; date -Is
printf 'host: '; uname -a
printf 'user: '; id -un
printf 'pasta: '; pwd
printf 'python: '; "$PY" --version 2>&1
printf 'display=%s wayland=%s session=%s desktop=%s\n' "${DISPLAY:-<vazio>}" "${WAYLAND_DISPLAY:-<vazio>}" "${XDG_SESSION_TYPE:-<vazio>}" "${XDG_CURRENT_DESKTOP:-<vazio>}"

linha "2. DIAGNOSTICO (somente leitura)"
"$PY" instalador/diagnosticar_linux.py 2>&1 || echo "FALHOU: diagnosticar_linux.py"

linha "3. TESTES AUTOMATIZADOS (41 esperados)"
"$PY" -m unittest testes.test_plataforma testes.test_placa testes.test_instalador_linux -v 2>&1 || echo "FALHARAM alguns testes"
"$PY" ferramentas/auditar_separacao.py --sem-servidor 2>&1 | tail -10 || echo "FALHOU: auditoria de separacao"
"$PY" -m unittest testes.test_separacao 2>&1 | tail -6 || echo "FALHOU: test_separacao ao vivo"

linha "4. SERVIDOR LOCAL + API"
"$PY" -m pandora web --sem-navegador > "$DADOS/servidor.log" 2>&1 &
SRV=$!
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  [ -f "$DADOS/cache/porta.txt" ] && break
  sleep 1
done
"$PY" - "$DADOS" <<'PYEOF' 2>&1
import json, sys, urllib.request, urllib.error
from pathlib import Path
dados = Path(sys.argv[1])
try:
    porta = int((dados / 'cache' / 'porta.txt').read_text().strip())
except Exception as e:
    print('SERVIDOR: sem porta gravada:', e); raise SystemExit(0)
sys.path.insert(0, str(Path.cwd()))
import os
os.environ['PANDORA_DADOS'] = str(dados)
from pandora.nucleo.credencial import cabecalho
base = f'http://127.0.0.1:{porta}'
def st(path, hdr=None):
    try:
        return urllib.request.urlopen(urllib.request.Request(base+path, headers=hdr or {}), timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code
print('porta:', porta)
print('GET / ->', st('/'))
print('GET /nova/ ->', st('/nova/'))
print('/api/versao (credencial) ->', st('/api/versao', cabecalho()))
print('/api/versao (sem credencial) ->', st('/api/versao'))
print('/api/versao (Host errado) ->', st('/api/versao', {**cabecalho(), 'Host': 'evil.example'}))
print('/api/projetos ->', st('/api/projetos', cabecalho()))
try:
    req = urllib.request.Request(base+'/api/desligar', data=b'{}', method='POST',
                                 headers={**cabecalho(), 'Content-Type': 'application/json'})
    print('/api/desligar ->', urllib.request.urlopen(req, timeout=10).status)
except Exception as e:
    print('/api/desligar -> ERRO', type(e).__name__, str(e)[:150])
PYEOF
wait "$SRV" 2>/dev/null || true
linha "LOG DO SERVIDOR"
cat "$DADOS/servidor.log" 2>/dev/null | head -30

linha "5. NAVEGADOR / MOTOR HTML (Nivel 2 e 3)"
NODE=$(command -v node || true)
printf 'node: %s %s\n' "${NODE:-AUSENTE}" "$([ -n "$NODE" ] && "$NODE" --version || true)"
for n in google-chrome chromium chromium-browser brave-browser microsoft-edge; do
  c=$(command -v "$n" || true)
  [ -n "$c" ] && printf 'navegador no PATH: %s -> %s\n' "$n" "$c"
done
CHROME=""
for base in "$DADOS/runtime/ms-playwright" "$HOME/.cache/ms-playwright" "${XDG_CACHE_HOME:-$HOME/.cache}/ms-playwright"; do
  for c in "$base"/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell; do
    [ -x "$c" ] && CHROME=$c && break 2
  done
done
if [ -z "$CHROME" ]; then
  for n in chromium chromium-browser google-chrome brave-browser microsoft-edge; do
    c=$(command -v "$n" || true)
    if [ -n "$c" ]; then CHROME=$c; break; fi
  done
fi
printf 'chrome para captura: %s\n' "${CHROME:-AUSENTE}"
if [ -n "$CHROME" ] && [ -z "${PANDORA_SEM_CAPTURA:-}" ]; then
  # Sem Puppeteer: o proprio Chromium faz o screenshot. Nenhum privilegio extra (seguranca do usuario).
  HTML='data:text/html,<body style="margin:0;background:%23123"><h1 style="color:%23f0b955;font:30px sans-serif">PANDORA</h1></body>'
  if "$CHROME" --headless --disable-gpu --hide-scrollbars --screenshot="$DADOS/tela.png" \
       --window-size=320,180 "$HTML" > "$DADOS/chrome.out" 2>&1 && [ -s "$DADOS/tela.png" ]; then
    printf 'captura_ok: true | bytes: %s | arquivo: %s\n' "$(wc -c < "$DADOS/tela.png" | tr -d ' ')" "$DADOS/tela.png"
  else
    printf 'captura_ok: false | motivo: '
    tail -5 "$DADOS/chrome.out" 2>/dev/null | tr '\n' ' '; echo
  fi
elif [ -n "$NODE" ] && [ -n "$CHROME" ] && [ -f motor_html/node_modules/puppeteer-core/package.json ]; then
  cat > "$DADOS/tela.mjs" <<'JSEOF'
import puppeteer from "puppeteer-core";
const chrome = process.argv[2];
try {
  const nav = await puppeteer.launch({ executablePath: chrome, headless: true, args: ["--enable-gpu-rasterization", "--ignore-gpu-blocklist", "--enable-zero-copy"], protocolTimeout: 30000 });
  const pg = await nav.newPage();
  await pg.setViewport({ width: 320, height: 180 });
  await pg.setContent("<body style='margin:0;background:#123'><h1 style='color:#f0b955;font:30px sans-serif'>PANDORA</h1></body>");
  const png = await pg.screenshot({ type: "png" });
  const gpu = await pg.evaluate(() => { const g = document.createElement("canvas").getContext("webgl2"); const e = g && g.getExtension("WEBGL_debug_renderer_info"); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : "?"; });
  console.log(JSON.stringify({ captura_ok: true, bytes: png.length, gpu: String(gpu).slice(0, 100) }));
  await nav.close();
} catch (e) {
  console.log(JSON.stringify({ captura_ok: false, erro: String(e).slice(0, 300) }));
  process.exit(1);
}
JSEOF
  cp "$DADOS/tela.mjs" motor_html/_tela_verificacao.mjs
  (cd motor_html && "$NODE" _tela_verificacao.mjs "$CHROME" 2>&1) || echo "FALHOU: captura de quadros"
  rm -f motor_html/_tela_verificacao.mjs
else
  echo "Sem Node + Chrome + node_modules: instale conforme INSTALAR-LINUX.md (secao 4) e rode de novo."
fi

linha "6. SOM"
ls /dev/snd 2>/dev/null | head -10 || echo "sem /dev/snd"
command -v pactl >/dev/null && pactl info 2>&1 | head -8 || echo "pactl ausente"

linha "FIM"
printf 'pasta temporaria (nao apagar ate eu pedir): %s\n' "$DADOS"
printf 'Se algo falhou, NAO desarme a seguranca do navegador nem use privilegios. Me envie esta saida.\n'
