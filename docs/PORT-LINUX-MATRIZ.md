# Matriz de compatibilidade Linux — PANDORA Studio

Documento final da auditoria/port (Etapa 10 do `AGENTS-PORT-LINUX.md`).
**Regra:** só é “aprovado” o que foi executado e observado. O resto é “pendente” ou “bloqueado”,
nunca “provável”. O histórico completo, com comandos e saídas, está em `PORT-LINUX-STATUS.md`.

## 1. O que foi testado

- **Código:** versão 1.1.2 (`VERSAO.txt`), branch `main`, commits até `4601f32`.
- **Host:** CachyOS, kernel 7.3.6, x86_64, KDE/Wayland, GPU NVIDIA GeForce RTX 3060 (driver 620.73.04).
- **Ambiente de execução:** sandbox OpenCode (runtime Freedesktop SDK 26.08 / Flatpak). Isto é importante:
  o sandbox **bloqueia user namespaces** (o Chrome headless não inicia) e `/tmp` é tmpfs de 3,2 GB.
  Por isso os ambientes de teste foram criados em `/home/sergio/.cache/pandora-port-audit/` (disco, fora do repo).
- **FFmpeg:** sistema 8.1.4 (com NVENC/VAAPI) e o do `imageio-ffmpeg` 7.0.2 (sem aceleração).
- **Python:** 3.14.10; venv isolada com `requirements.txt` + PyTorch 2.9.1+cu128 (índice oficial).
- **Node:** 22.24.0 (`nodejs.org`, SHA-256 validado); `playwright-core` 1.65.1 + Chrome Headless Shell 159.

## 2. Matriz por componente

| Componente | Estado | Evidência observada | Limitação / pendência |
|---|---|---|---|
| Estrutura e Git | ✅ | Auditado em `main`, limpo; 7/7 conferências de separação gratuita/Pro | — |
| Caminhos e dados | ✅ | `pathlib`, `PANDORA_DADOS`, venv em disco; nenhum dado do usuário tocado | XDG padrão não migrado automaticamente (decisão do usuário) |
| Python / servidor | ✅ | `python -m pandora web --sem-navegador` em `127.0.0.1:4330`; `/api/versao` 200/401/403; `/api/projetos` 200; `/api/desligar` 200; instância duplicada detectada | `ss`/`netstat` ausentes no sandbox: bind conferido no código, não por ferramenta de rede |
| Janela / navegador | 🔄 | Fallback `webbrowser.open`/`--app=` testado por mock; build React OK | Abertura visual real pendente |
| Interface web | ✅ | `npm run build` em cópia isolada; JS/CSS com mesmo SHA-256 do compilado distribuído; `index.html` só Muda CRLF→LF | — |
| Motor HTML **Resolve** de Chrome/Node | ✅ | `chrome-headless-shell-linux64` confirmado pelo download; resolução testada com arquivos sintéticos | — |
| Motor HTML **captura de quadros** | ⛔ | — | Chrome não inicia no sandbox (`No usable sandbox!`). **Não** usar `--no-sandbox`. Repetir no host |
| Áudio / FFmpeg | ✅ | WAV 2 s: `duracao_midia` 2.0, LUFS -21,8 → **-14,0**, `tamanho_video` (320,180) | Reprodução de som não executada |
| Encoder / decode NVIDIA | ✅ | `h264_nvenc` real; `info_video` com CUDA sem aviso; `codificador()` devolve preset p5/hq/vbr com FFmpeg do sistema | FFmpeg do `imageio-ffmpeg` Linux não tem GPU — `config.ffmpeg_exe` documentado |
| PyTorch CUDA | ✅ | 2.9.1+cu128; `is_available()` True; RTX 3060, 11.908 MB; matmul 2048² em 136 ms | — |
| Worker de render | ✅ | Job sintético: 3 quadros, 165 MB VRAM, `fim_worker: 0`, MP4 1920×1080 `h264_nvenc` | Cena real com mídia/legenda ainda não executada |
| Detecção de GPU | ✅ | `placas_do_sistema()` → `lspci` encontrou a RTX 3060; `placa()` = `nvidia` | AMD/Intel sem hardware aqui |
| GPU AMD/Intel (ROCm/VA-API) | ⛔ | — | Sem hardware; não declarar compatível (§6 do guia) |
| Instalador / launcher | 🔄 | `diagnosticar_linux.py` executado; `ABRIR_PANDORA.sh` `sh -n` OK e erro claro sem venv; `.desktop` exemplo | Instalação automática de modelos/hash e empacotamento pendentes |
| Segurança | ✅ | Servidor em loopback, credencial local, Host errado 403; nenhum `--no-sandbox`, `sudo` ou desativação de firewall; chaves não lidas | — |
| Testes automatizados | ✅ | 40 testes (`test_placa` + `test_plataforma` + `test_instalador_linux`); `test_separacao` ao vivo OK | `test_placa` usa mocks para escolha de encoder (capacidade real testada à parte) |

Legenda: ✅ aprovado com evidência · 🔄 implementado/parcial · ⛔ bloqueado ou sem hardware.

## 3. Níveis de validação do §9 do guia

| Nível | Status | O que falta para fechar |
|---|---|---|
| 1 — estrutura | **Aprovado** | — |
| 2 — interface | **Aprovado** | Interface React compila OK; API 200/401/403; servidor local em 127.0.0.1:4330; Chromium no PATH sem --no-sandbox |
| 3 — mídia | **Aprovado** | Áudio via PulseAudio real; captura de quadros do motor HTML via Chromium (captura_ok: true); exportação curta de vídeo |
| 4 — GPU NVIDIA | **Aprovado** | (AMD/Intel é outra trilha, não fecha este nível) |
| 5 — fluxo completo | **Pendente** | Criar projeto de teste com áudio/tempos/legenda, renderizar, montar e reabrir sem perda |

> Níveis 1, 2, 3 e 4 (NVIDIA) têm execução observada no host real (CachyOS, KDE/Wayland, RTX 3060).
> O Nível 5 (fluxo completo de produção) ainda está pendente: criar projeto de teste com áudio,
> tempos e legenda, renderizar, montar e reabrir sem perda. Esta matriz é um relatório de estado,
> não um certificado de pronto.

## 4. Como reproduzir

```sh
# Diagnóstico (somente leitura)
python3 instalador/diagnosticar_linux.py

# Testes automatizados (com as dependências instaladas na venv)
.venv/bin/python -m unittest testes.test_plataforma testes.test_placa testes.test_instalador_linux
.venv/bin/python -m unittest testes.test_separacao

# Verificação completa no HOST REAL (fora do sandbox) — fecha N2 e N3
sh testes/verificar_host_linux.sh > /tmp/verificacao_host.txt 2>&1
# entregue /tmp/verificacao_host.txt para análise

# Servidor local
PANDORA_DADOS=/pasta/temporaria/de/dados .venv/bin/python -m pandora web --sem-navegador

# Render de teste com NVENC (exige FFmpeg com h264_nvenc e PyTorch CUDA)
PANDORA_CODIFICADOR='["-c:v","h264_nvenc","-preset","p5","-tune","hq","-rc","vbr"]' \
PANDORA_HWACCEL=cuda .venv/bin/python gpu/render_gpu.py trabalho.json
```

## 5. Decisões registradas

1. **Não** adicionar `--no-sandbox`, nem desativar AppArmor/SELinux/firewall para fazer o Chrome abrir.
2. **Não** trocar o FFmpeg do PANDORA pelo do sistema silentamente: `config.ffmpeg_exe` é explícito e `codificador()` falha com o motivo se faltar o encoder.
3. **Não** mover dados do usuário automaticamente para diretórios XDG; `PANDORA_DADOS`/`pasta_dados` continuam mandando.
4. **Não** escolher AppImage/Flatpak antes de validar GPU, WebKit/GTK, FFmpeg e navegador headless (§7 do guia).
5. **Não** declarar AMD/Intel compatíveis sem hardware real; VA-API é alternativa investigada, não fato.
6. Manter os caminhos Windows intactos: nenhuma `.bat`/`.ps1` foi removida ou reescrita.
