# Status do Port Linux — PANDORA Studio

Documento de rastreamento exigido por `AGENTS-PORT-LINUX.md` (§4, passo 6).
Regra: um nível de teste (§9 do guia) só é “aprovado” com execução observada.
O que não foi executado fica **pendente**, nunca aprovado.

- **Última atualização:** 2026-12-17 — Etapa 12: instalador NVIDIA Linux, PyTorch CUDA e provedor ONNX CUDA implementados; execução de CI aprovada. A validação de hardware no host do mantenedor continua pendente.
- **Versão auditada:** PANDORA Gratuito 1.1.2 (`VERSAO.txt`), branch `main`.
- **Classificação usada (§4.5):** `Windows` = exclusivo do Windows · `Multi` = multiplataforma ·
  `Linux OK?` = dependência que pode ter suporte Linux, a confirmar · `Adaptar` = exige substituição/adaptação.

## 1. Ambiente de referência desta auditoria

| Item | Valor observado | Fonte |
|---|---|---|
| Distribuição (host) | CachyOS (kernel `7.3.6-3-cachyos`) | `uname -a` |
| Arquitetura | `x86_64` | `uname -m` |
| Sessão gráfica | Wayland, KDE (`XDG_SESSION_TYPE=wayland`) | ambiente |
| GPU | NVIDIA GeForce RTX 3060 LHR (GA106), `01:00.0 VGA` | `lspci` |
| Disco livre | 403 GB de 954 GB | `df -h .` |
| Python **neste sandbox** | 3.14.10 (sem pip no sistema, mas **venv criada** em `/tmp/opencode/audit/probevenv` com pip 26.2.2 e **todos** os pacotes de `requirements.txt` instalados — incluindo `pywebview 6.2.1`). `torch` ainda ausente (Etapa 6) | `python3 -m venv`, `pip install -r requirements.txt` |
| Node **neste sandbox** | ausente (`node`/`npm` não encontrados) | `which` |
| FFmpeg do sistema | 8.1.4 (`/usr/bin/ffmpeg`), com `--enable-vaapi --enable-amf` e NVENC | `ffmpeg -version` |
| Drivers GPU neste sandbox | `nvidia-smi` ausente; `/dev/dri/renderD128` presente | `ls /dev/dri` |

> **Ressalva importante:** as verificações rodaram dentro do sandbox do OpenCode
> (runtime Freedesktop SDK 26.08 / Flatpak), não no host “puro”. Ausência de pip/Node/torch aqui
> **não** prova ausência no host. Antes de declarar qualquer dependência aprovada (§9), repetir
> no host ou no instalador Linux. `XDG_*` aqui aponta para `~/.var/app/ai.opencode.opencode/…`
> (sandbox) e não deve ser usado como padrão do PANDORA.

## 2. Verificações executadas (Etapa 1)

| Verificação | Comando | Resultado observado |
|---|---|---|
| Estado do repositório | `git status/log` | `main` limpa; 1.1.2. Push inicial rejeitado (remote tinha `AGENTS-PORT-LINUX.md`); resolvido com `pull --rebase` |
| Auditoria de separação (existente) | `python3 ferramentas/auditar_separacao.py --sem-servidor` | ✅ 7 conferências OK, exit 0 (stdlib, Python 3.14) |
| Importação Nível 1 | `from pandora.nucleo.servidor import porta` | ✅ OK — porta padrão 4330 |
| Importação do servidor | `from pandora.nucleo.servidor import web` | ❌ `ModuleNotFoundError: PIL` — esperado sem deps; **não é bug**, é ambiente sem venv |
| Testes existentes | `python3 -m unittest testes.test_separacao` | ❌ falha **antes** do teste: `testes/__init__.py` → `mascara_nucleos` importa `psutil` antes do guarda `os.name != "nt"` (**bug real de port**, Etapa 2) |
| `creationflags` no POSIX | `Popen(..., creationflags=0x08000000)` | ❌ `ValueError: creationflags is only supported on Windows` (com `0` funciona) |
| Encoders do FFmpeg do sistema | `ffmpeg -encoders` | `h264_nvenc` ✅ · `h264_amf` ✅ (listado) · `h264_vaapi` ✅ · `h264_qsv` ❌ · `libx264` ✅ |
| HWAccel do FFmpeg | `ffmpeg -hwaccels` | `vdpau, cuda, vaapi, drm, vulkan, amf` — **sem** `d3d11va` (esperado no Linux) |
| **Codificação NVENC real (Nível 4 parcial)** | `ffmpeg -f lavfi -i testsrc… -c:v h264_nvenc` 10 quadros 320×180 | ✅ exit 0, arquivo de 30 KB gerado (`/tmp/opencode/audit/test_nvenc.mp4`) — prova encoder+driver neste ambiente; **não** prova PyTorch CUDA nem o caminho `render_gpu.py` |
| Decode CUDA real | `ffmpeg -hwaccel cuda -i test_nvenc.mp4 -f null -` | ✅ exit 0 |
| Decode VAAPI | `ffmpeg -hwaccel vaapi -i … -f null -` (sem `-vaapi_device`) | ⚠️ exit 0, mas sem dispositivo explícito é **inconclusivo** — repetir com `/dev/dri/renderD128` |
| `shell=True` no código | busca em `*.py/*.mjs/*.js` | ✅ 0 ocorrências |

### Etapa 3 — inicialização Linux (servidor real, venv temporária)

Tudo em `PANDORA_DADOS=/tmp/opencode/audit/dados` — **nenhum dado do usuário tocado**.

| Verificação | Resultado observado |
|---|---|
| `pip install -r requirements.txt` na venv | ✅ todos os pacotes (Python 3.14), incluindo pywebview |
| `from pandora.nucleo.servidor import web` | ✅ OK (antes falhava por `PIL`) |
| Subida: `python -m pandora web --sem-navegador` | ✅ `PANDORA aberto em http://127.0.0.1:4330/` |
| Thread `_vigiar_downloads` | ❌ morria com `ModuleNotFoundError: winreg` → **corrigido** (guarda por `eh_windows()` + `except ImportError`); servidor final: 0 tracebacks ✅ |
| `GET /` e `GET /nova/` | ✅ 200 / 200 |
| `/api/versao` com credencial / sem / com Host errado | ✅ 200 / 401 / 403 |
| `/api/projetos` com credencial | ✅ 200 |
| `/api/desligar` (POST) | ✅ 200, processo encerrou |
| `testes.test_separacao` ao vivo (com a venv) | ✅ 1 teste OK — antes falhava por `PIL`, sem alterar o teste |
| Segunda instância com o mesmo `PANDORA_DADOS` | ✅ detectou “PANDORA já está ligado” e saiu sem derrubar a primeira (msg “abrindo a janela” aparece mesmo com `--sem-navegador`; comportamento preexistente, inofensivo) |
| Bind | Código fixo em `127.0.0.1` (`ThreadingHTTPServer(("127.0.0.1", PORTA))`); não foi possível confirmar por `ss`/`netstat` **neste sandbox** (Ferramentas ausentes) — registrado como pendente de confirmação |
| `abrir_janela` no Linux | Nenhum Chromium no PATH do sandbox → `webbrowser.open` (via `xdg-open`); ramo `--app=` testado por mock. Sem abertura visual real (pendente Nível 2) |

### Etapa 4 — interface e motor HTML (parcial)

Tudo baixado/instalado em `/tmp/opencode/audit` (sem `sudo`, sem tocar no sistema).

| Verificação | Resultado observado |
|---|---|
| Node.js 22.24.0 (`nodejs.org/dist`) | ✅ SHA-256 conferido por `SHASUMS256.txt`; `node -v`/`npm -v` OK |
| `playwright-core 1.65.1` + `puppeteer-core` | ✅ `npm install` no cópia isolada do motor |
| Chrome Headless Shell 159.0.8154.6 (revisão 1255, origem Playwright) | ✅ baixado em `/tmp`, `--version` executa, `ldd` sem bibliotecas faltando |
| Padrão `chrome-headless-shell-linux64/chrome-headless-shell` | ✅ **confirmado** pelo download real (antes era hipótese na `plataforma.py`) |
| Build React (cópia de `interface/` + `oraculo/`) | ✅ `npm run build` ok em 0,6 s (aviso de chunk >500 kB, preexistente) |
| Compilado distribuído × gerado | Lista de arquivos idêntica; `index-*.js` e `index-*.css` com **mesmo SHA-256**; só `index.html` difere por CRLF→LF (sem mudança funcional) |
| Captura de quadros com o Chrome | ❌ **pendente**: o navegador não inicia neste sandbox (`No usable sandbox!` — user namespaces bloqueados pelo Flatpak). **Não** usei `--no-sandbox` (§8: não desarmar mecanismos de segurança). Repetir no host/CachyOS |
| `chrome()` no Linux | Adaptado: padrões linux64, `~/.cache/ms-playwright` / `XDG_CACHE_HOME`; teste com arquivo sintético ✅ |
| `node()` no Linux | Adaptado: `runtime/node/bin/node` + `PATH`; teste com arquivo sintético ✅ |
| Args dos `.mjs` | `--use-angle=d3d11` só quando `so !== "linux"`; trabalho antigo preservado; nenhum `--no-sandbox` ✅ |
| `testes.test_plataforma` | **14 testes ✅** (inclui resolução do motor e leitura dos `.mjs`) |

### Etapa 5 — áudio e ferramentas externas

| Verificação | Resultado observado |
|---|---|
| `ffmpeg_exe()` padrão | `imageio-ffmpeg` 7.0.2-static — **sem** `h264_nvenc`, `h264_amf`, `h264_vaapi` (confirmado por `ffmpeg -encoders`) |
| FFmpeg do sistema 8.1.4 | ✅ `h264_nvenc`, `hevc_nvenc`, `h264_vaapi`, `libx264`; `-hwaccel cuda` decodificou o vídeo de teste |
| WAV sintético (2 s, 440 Hz) | ✅ criado; `duracao_midia` = 2.0; `medir_lufs` = -21.8 LUFS |
| `normalizar_ffmpeg()` | ✅ -21.8 → **-14.0 LUFS** (alvo), 96.000 amostras, JSON gravado |
| `tamanho_video()` | ✅ (320, 180) |
| `info_video()` com FFmpeg empacotado | ⚠️ `cuda` falha e cai no CPU **com aviso honesto** (antes: `d3d11va` e aviso enganoso) |
| `info_video()` com `/usr/bin/ffmpeg` + `PANDORA_PLACA=nvidia` | ✅ CUDA real, **sem aviso**, 10 quadros/320×180 |
| `codificador()` sem encoder | ✅ falha com `ErroGPU`: “não oferece h264_nvenc … não troca por CPU em silêncio” |
| `config.ffmpeg_exe` → `/usr/bin/ffmpeg` | ✅ `codificador()` devolve `['-c:v','h264_nvenc','-preset','p5','-tune','hq','-rc','vbr']` |
| `yt-dlp` | ✅ importa (versão 2026.12.12) — nenhum download de terceiros feito |
| Fontes | ✅ DejaVu/Fira/Noto presentes; build React já gerou suas TTF |
| Dispositivo de som | `/dev/snd` presente (controlC0..2); reprodução não executada (sem Nível 3) |

### Etapa 6 — GPU NVIDIA (aprovada neste ambiente)

Ambiente em `/home/sergio/.cache/pandora-port-audit/venv` (fora do repo; `/tmp` é tmpfs e não coube).

| Verificação | Resultado observado |
|---|---|
| PyTorch 2.9.1+cu128 (índice oficial) | ✅ instalado no Python 3.14; `torch.cuda.is_available()` = **True** |
| Placa / VRAM | ✅ `NVIDIA GeForce RTX 3060` (capacidade 8.6), 10.430 MB livres de 11.908 MB |
| Cálculo real | ✅ matmul 2048×2048 fp16 em 135,6 ms, resultado finito, pico 52 MB |
| Detecção no Linux | ✅ `placas_do_sistema()` achou a RTX 3060 por `lspci` (sem `nvidia-smi`); `placa()` = `nvidia` |
| Worker `render_gpu.py` com job sintético (foto → 3 quadros) | ✅ `{"ok":1,"quadros":3,"fps":5.76}`, `{"vram_pico_mb":165,"gpu":"NVIDIA GeForce RTX 3060"}`, `{"fim_worker":0}` |
| Vídeo gerado | ✅ `cena.mp4` 1920×1080, 30 fps, 3 quadros, `encoder: Lavc62.28.104 h264_nvenc` (confirmado por `ffmpeg -i`) |
| Env do worker | ✅ `PANDORA_CODIFICADOR` (NVENC) e `PANDORA_HWACCEL=cuda`; os 3 decode points usam a variável |
| Testes | ✅ 35 testes (`test_placa` + `test_plataforma`) |

**Níveis do §9:** **Nível 1 aprovado** (importação, caminhos, config, subida/encerramento do servidor, porta e instância duplicada — todos executados e observados).
**Nível 2 parcial** (build e compilado conferidos; abertura visual pendente). **Nível 3 parcial** (áudio lido/normalizado; captura de quadros e exportação pendentes).
**Nível 4 NVIDIA aprovado** (PyTorch CUDA, decode e encode NVENC reais, render de cena). AMD/Intel = pendente (sem hardware aqui). **Nível 5 pendente**.

## 3. Inventário de dependências

| Camada | Fonte | Conteúdo | Situação Linux |
|---|---|---|---|
| Python base | `requirements.txt` | requests, pillow, numpy, edge-tts, imageio-ffmpeg, yt-dlp, psutil, soundfile, pyloudnorm, num2words, **pywebview 6.2.1** | Wheels Linux existem p/ maioria; pywebview exige backend GTK/Qt (§5.3) — a confirmar |
| Python da GPU | `instalador/requisitos_gpu.txt` | transformers, easyocr, opencv, scipy… + PyTorch **fora** desta lista (instalador baixa 2.9.1 CUDA/ROCm **Windows**) | CUDA Linux: wheel oficial `download.pytorch.org/whl/cu121+` — a testar; ROCm Linux: trilha separada (§6) |
| FFmpeg | `imageio-ffmpeg` (`util.ffmpeg_exe()`) | binário empacotado por plataforma | ⚠️ **Etapa 5:** o do Linux é 7.0.2-static **sem NVENC/AMF/VAAPI**; o do sistema (8.1.4) tem NVENC/VAAPI. `config.ffmpeg_exe` permite apontar explicitamente |
| Node / interface | `interface/package.json` | React 19 + Vite 8 (só build); produto compilado em `pandora/web/nova/` | `Multi` — build a testar (sem Node neste sandbox) |
| Node / motor HTML | `motor_html/package.json` | `playwright-core` + `puppeteer-core` (usam Chrome **externo**, `job.chrome`) | `Adaptar` — resolução do Chrome está Windows-only (ver tabela §4) |
| Instalador atual | `instalador/instalar.ps1`, `venv.ps1`, `.bat` | Python 3.12 embutido, Node 22, Chrome headless **win64**, modelos ~7 GB | `Windows` — preservar; instalador Linux é trabalho da Etapa 9 (§7 do guia) |
| Serviços externos | `DEPENDENCIAS.md` | IA de texto (Claude Code/Codex…), TTS por API, Hugging Face, npm/PyPI | `Multi` — CLIs de IA no Linux a confirmar por ferramenta (§7 etapa 5) |

## 4. Mapa de bloqueios por componente

| Componente | Arquivos | Bloqueio encontrado | Alternativa investigada | Teste necessário | Estado |
|---|---|---|---|---|---|
| Caminhos/dados | `pandora/nucleo/caminhos.py:15-32` | Nenhum estrutural: `pathlib`, `PANDORA_DADOS`/`pasta_dados`, padrão = pasta do programa. Falta só a decisão XDG (§5.2) — **sem mover dados automaticamente** | Manter `PANDORA_DADOS`; instalador Linux poderá sugerir `~/.local/share/pandora-studio` como escolha explícita | Criar projeto em sandbox temporário com `PANDORA_DADOS` (Nível 1) | Em análise (Etapa 2) |
| Camada de plataforma | `pandora/nucleo/plataforma.py` (novo, Etapa 2a) | Detecção de SO, `Scripts/` vs `bin/`, nomes de executáveis e HWAccel espalhados com condicionais Windows | Módulo pequeno só stdlib: `eh_windows/eh_linux`, `python_do_venv`, `padroes_chrome_headless`, `nome_node`, `hwaccel_decode`. **Ainda não integrado** aos chamadores (util/render/motor) — integração nas Etapas 3–6 | `testes/test_plataforma.py`: 7 testes ✅ (2026-12-16) | Fundação implementada e testada; integração pendente |
| Detecção de GPU | `pandora/nucleo/util.py` (`_placas_windows`, `_placas_linux`, `placas_do_sistema`, `placa`), `gpu_ajuste.py`, `perfil_maquina.py`, `rotas_beta.py` | `Get-CimInstance Win32_VideoController` via PowerShell; no Linux retornava `()` → `placa()=None` | **Etapa 6:** `_placas_linux()` por `nvidia-smi`→`lspci`; `placas_do_sistema()` central; `PANDORA_PLACA`/`config.placa` seguem como override | Nível 4: ✅ RTX 3060 detectada por lspci, matmul real e VRAM lidas | ✅ NVIDIA aprovado; AMD/Intel pendente |
| Encoder por placa | `util.py` (`PLACAS`, `encoders_do_ffmpeg`, `codificador`), `pc_fraco.py` | AMD = `h264_amf` presumido; FFmpeg empacotado no Linux **não tem** encoder de placa. Escolher sem conferir daria erro no meio do render | **Etapa 5:** conferência por `ffmpeg -encoders` (cacheada) + `config.ffmpeg_exe` para apontar FFmpeg com GPU; erro claro, sem fallback silencioso. NVIDIA NVENC provado; AMD/Intel VA-API seguem a provar | Codificação curta por encoder declarado (Nível 4) | NVIDIA parcial; demais pendentes |
| Decode na GPU | `util.py` (`info_video`, `_env_gpu`), `gpu/render_gpu.py` (3 pontos) | `info_video` usava `d3d11va` fixo (aviso enganoso observado); os 3 pontos do render também | **Etapas 5/6:** `info_video` usa `hwaccel_decode(placa())` (cuda ✅ provado); `_env_gpu()` manda `PANDORA_HWACCEL` ao worker (padrão d3d11va no Windows); render usa a variável nos 3 pontos. 20 testes ✅ — sem PyTorch ainda não executável | Decode curto no worker com PyTorch CUDA (Nível 4) | Código adaptado e testado; execução pendente do PyTorch |
| ROCm/HIP no render | `gpu/render_gpu.py:37-46` | `ctypes.WinDLL(...amdhip64*.dll).hipSetDeviceFlags` quando `torch.version.hip` | Linux: `ctypes.CDLL("libamdhip64.so")` — **só após** confirmar matriz ROCm (§6) | Import + scheduling num host ROCm real | Bloqueado (sem AMD Linux aqui) |
| Encerrar worker GPU | `gpu/render_gpu.py:1728`, `gpu/whisper_gpu.py:153` | Nenhum: já guardado por `os.name == "nt"` (`TerminateProcess`), senão `os._exit` | Manter | Executar worker até o fim (Nível 4) | Multi ✅ (código) |
| Limite de recursos | `util.py:150-159`, `nucleos_cpu.py` | Job Object guardado (retorna `""` fora do Windows) ✅, **mas** `mascara_nucleos` importava `psutil` antes do guarda → quebrava testes e quem chama antes da trava (`mascara_nucleos` também usado em `reinado/mapa.py:154`, `reinado/motor/exporta.py:31`) | **Feito (2a):** curto-circuito `nucleos<=0` antes do import; `psutil` só quando `fisicos` não vem dado, com fallback `os.cpu_count()`; `afinidade_atual` degrada para `"afinidade não lida"` (frase existente) | `testes.test_plataforma` ✅; `testes/__init__` agora carrega no Linux sem psutil | Corrigido e testado (2a); trava por afinidade no Linux segue pendente |
| Processos filhos | `util.py:669-700` (`abrir_solto`, `rodar_com_prazo`), 16 arquivos com `creationflags` | Usos via `getattr(CREATE_NO_WINDOW, 0)` são seguros no Linux (0). **Exceções literais:** `PANDORA.pyw` (`0x08000008`) e `util.py:226` (só alcançável no Windows) | Trocar literal do `PANDORA.pyw` por `getattr` na Etapa 3; `shell=True` = 0 ✅ | Subir servidor filho no Linux (Nível 1) | Em análise |
| Janela própria | `pandora/nucleo/servidor/janela_propria.py` (inteiro), `pywebview==6.2.1` | 100% Windows: WebView2, WinForms (`NotifyIcon`/bandeja), `dwmapi`, `user32`, `pythonnet` | Fallback já existe: `abrir()` retorna `False` → `web.abrir_janela()` → `webbrowser`. pywebview 6.x no Linux usa GTK/WebKitGTK ou Qt — **a confirmar** (§5.3) | Abrir interface no navegador padrão (Nível 2); depois avaliar backend GTK | Não iniciado (Etapa 3) |
| Janela no navegador | `pandora/nucleo/servidor/web.py` (`abrir_janela`), `plataforma.nomes_navegador_app` | Candidatos só `C:\…\brave.exe/msedge.exe/chrome.exe` + `%LOCALAPPDATA%`; `GetSystemMetrics` protegido por `try/except` (cai para 1500×1080) ✅ degradação parcial | **Feito (Etapa 3):** ramo Windows intacto; Linux procura Chromium no `PATH` (`--app=`) e cai para `webbrowser.open`. 2 testes com mock ✅; abertura visual segue pendente | Nível 2: abrir de verdade num desktop Linux | Implementado; teste visual pendente |
| Entrada/lançador | `PANDORA.pyw`/`.bat` (Windows, preservados), `ABRIR_PANDORA.sh` (novo), `instalador/pandora.desktop` | `MessageBoxW`, `Scripts/python.exe`, `creationflags` literal no arquivo Windows — não executado no Linux | **Etapa 9:** launcher `.sh` usa `python_do_venv()` e `python -m pandora web` (delega porta, instância duplicada e navegador); erro em texto quando não há venv (✅ testado); sem privilégios, sem `--no-sandbox` | Nível 1: ✅ instância única + porta 4330 (servidor real) | Linux implementado e testado; abertura visual pendente |
| Servidor/porta | `pandora/nucleo/servidor/web.py`, `porta.py` | Nenhum estrutural: stdlib `ThreadingHTTPServer`, só `127.0.0.1`, faixa 4330–4339, credencial local, `e_minha()` portável | Mantido sem alteração | **Nível 1 executado:** subir, `/api/versao` (200/401/403), `/api/projetos`, `/api/desligar`, instância duplicada ✅ | ✅ aprovado (Etapa 3) |
| Motor HTML (Chrome/Node) | `pandora/nucleo/motion/motor_html.py`, `motor_html/render.mjs`, `animado.mjs` | `chrome()`: glob win64 + `%LOCALAPPDATA%`. `node()`: `node.exe` + `C:\Program Files`. `d3d11` fixo nos `.mjs` | **Feito (Etapa 4):** resolução por SO via `plataforma.py` (linux64 confirmado); `so` no job.json; d3d11 só no Windows. **Bloqueio de ambiente:** Chrome não inicia no sandbox (sem user namespaces), sem `--no-sandbox` por §8 | Nível 3: captura de quadros no host Linux | Código adaptado e testado; captura pendente ( ambiente ) |
| Interface web | `interface/` (React/Vite), `oraculo/web/`, `pandora/web/nova/` (compilado) | Nenhum estrutural: o build depende de `oraculo/web/*.js` por caminho relativo (copiar só `interface/` quebra — artefato do isolamento, não bug) | Build em cópia isolada com Node 22.24.0; JS/CSS idênticos ao distribuído; `index.html` só muda CRLF→LF | Nível 2: build ✅; servir + API ✅ (Etapa 3) | Build aprovado; abertura visual pendente |
| Instalador/diagnóstico | `instalador/*.ps1` (Windows, preservados), `instalador/diagnosticar_linux.py`, `ABRIR_PANDORA.sh`, `instalador/pandora.desktop`, `INSTALAR-LINUX.md` | PowerShell/Windows em tudo; `baixar_modelos.py` referencia `.exe` | **Etapa 9:** diagnóstico Linux somente leitura (executado ✅: distro/kernel/sessão/Python/Node/FFmpeg com encoders/GPU/driver/VRAM/disco/estado do PANDORA); launcher `.sh` com `sh -n` ✅ e erro claro sem venv ✅; `.desktop` é exemplo, não instalado sozinho. Windows intacto | Instalação automática com download de modelos/hash: pendente | Diagnóstico + launcher implementados e testados; instalador automático pendente |
| PC fraco (CPU) | `pandora/nucleo/pc_fraco.py`, `util.py:180-207` | A trava principal é Job Object (Windows); fora dele o limite vira no-op silencioso no Linux — **não pode** virar “sucesso falso” (§6 fallback explícito) | `os.sched_setaffinity`/`nice` quando disponível, com aviso no registro; limites documentados | Medir teto aplicado no Linux | Não iniciado (Etapas 2/6) |
| Atualização | `pandora/nucleo/atualizacao.py`, `ATUALIZAR_PANDORA.bat` | Referências a `.bat` | `git pull` portável; resto na Etapa 9 | Atualizar cópia de teste sem tocar em dados | Não iniciado |
| Testes | `testes/__init__.py`, `test_placa.py`, `test_separacao.py`, `test_plataforma.py`, `test_instalador_linux.py`, `testes/verificar_host_linux.sh` | `__init__` quebrava no Linux sem `psutil` (corrigido na 2a); `test_separacao` ao vivo falhava por `PIL` (venv criada na Etapa 3) | **41 testes ✅** (14 `test_placa` + 21 `test_plataforma` + 6 `test_instalador_linux`). `auditar_separacao.py --sem-servidor`: 7/7 ✅. `testes.test_separacao` ao vivo: ✅ com a venv. Script `verificar_host_linux.sh` pronto para o host real (`sh -n` ✅, sem privilégios) | Rodar o script no host e entregar a saída para fechar N2/N3 | Nível 1 e 4 (NVIDIA) ✅; captura e Nível 5 pendentes |

## 5. Ordem de execução e próximo passo

1. ✅ **Etapa 1 — Auditoria** (este documento).
2. ✅ **Etapa 2 — Compatibilidade**: fundação (`plataforma.py`, correção do `psutil`,
   `test_plataforma.py` — hoje 21 testes —, integração: downloads, janela, motor, FFmpeg).
3. ✅ **Etapa 3 — Inicialização Linux**: venv isolada, servidor real em `127.0.0.1`, API com
   credencial, instância duplicada, navegador padrão/`--app=`. Nível 1 aprovado.
   **Pendente:** bind confirmado por ferramenta de rede (`ss`/`netstat` ausentes no sandbox).
4. 🔄 Etapa 4 — build ✅, compilado conferido ✅, resolução de Chrome/Node ✅; **captura pendente** (Chrome não abre neste sandbox — repetir no host, sem desarmar segurança).
5. ✅ Etapa 5 — áudio/FFmpeg: LUFS ✅, decode CUDA ✅, `config.ffmpeg_exe` ✅, 18 testes. **Pendente:** reprodução de som e exportação (Nível 3).
6. ✅ Etapa 6 — GPU NVIDIA **aprovada**: PyTorch 2.9.1+cu128, RTX 3060 detectada, matmul real, worker de render com NVENC (1920×1080, `h264_nvenc`). Ambiente em `/home/sergio/.cache/pandora-port-audit/venv` (o `/tmp` é tmpfs de 3,2 GB — sem espaço). ⬜ Etapa 7 — AMD/Intel (sem hardware aqui; VA-API a provar).
7. ⬜ Etapa 8 — Fluxo completo (dependente da captura de quadros do Chrome num desktop Linux).
8. 🔄 Etapa 9 — instalador/launcher: diagnóstico somente leitura ✅, `ABRIR_PANDORA.sh` ✅, `.desktop` de exemplo ✅, `INSTALAR-LINUX.md` ✅. Instalação automática de modelos/hash e empacotamento seguem pendentes — não escolher formato antes de validar dependências (§7 do guia).
9. ✅ Etapa 10 — Matriz de compatibilidade em `docs/PORT-LINUX-MATRIZ.md`, com níveis 1-5, evidências, pendências e decisões registradas. README atualizado com os links do port.

**Fora de escopo desta auditoria:** qualquer alteração funcional (nenhuma foi feita na Etapa 1,
só este documento), instalação de pacotes do sistema, `sudo`, drivers — nada disso sem autorização (§2.10).
## Atualização 2026-12-17 — Etapas 11 e 12: ambiente GPU NVIDIA Linux

- `instalador/ambientes_linux.py` cria/valida `runtime/venv_gpu` usando `python -m venv`, sem `--system-site-packages`. Confere o executável, `pyvenv.cfg` e `pip`; não apaga nem recria pastas existentes.
- **Decisão técnica:** um venv filho com `--system-site-packages` não herda os pacotes instalados somente no venv pai; vê os pacotes do interpretador-base. Por isso, no Linux o PyTorch é instalado diretamente em `runtime/venv_gpu`, sem compartilhar a `.venv` principal.
- `instalador/requisitos_gpu_linux.txt` reúne as dependências GPU Linux e ONNX Runtime GPU 1.26.0. O instalador fixa PyTorch 2.9.1+cu128, torchvision 0.24.1+cu128 e torchaudio 2.9.1+cu128; instala `facenet-pytorch` sem dependências extras.
- `instalador/instalar_gpu_linux.py` é o ponto de entrada interativo. Exige Linux x86_64, Python 3.11–3.14 e detecção de NVIDIA; pede confirmação antes de baixar. Não instala drivers, CUDA do sistema, pacotes globais nem usa `sudo`.
- `instalador/ambientes_linux.py` verifica as versões instaladas e a presença de `CUDAExecutionProvider`; depois `sonda_placa.py` executa um kernel CUDA real. A sonda só roda quando o mantenedor executar o instalador no host com GPU.
- `gpu/cabecas_gpu.py`: Windows mantém DirectML; Linux NVIDIA seleciona CUDA Execution Provider, importa PyTorch antes do ONNX Runtime e desativa fallback silencioso para CPU. AMD/Intel Linux continuam sem provedor validado.
- `instalador/diagnosticar_linux.py` consulta o Python configurado em `config.python_gpu` para obter versão do Torch, disponibilidade CUDA, nome da GPU e VRAM, em vez de importar Torch no Python que executa o diagnóstico.
- `INSTALAR-LINUX.md` documenta o comando opcional: `.venv/bin/python instalador/instalar_gpu_linux.py`.
- GitHub Actions: execução **#28**, commit `aca0dedf469669479f5b86c558c54d6c0ed6a936`, Ubuntu 24.04 — **concluída com sucesso**. Sintaxe Python/Shell, testes Linux, auditoria de separação e build React passaram. Link: https://github.com/SM-Projetos/PANDORA-Studio-LINUX/actions/runs/50095227368.
- **Limite da evidência:** o GitHub Actions não possui GPU NVIDIA e não executou o instalador, não baixou PyTorch CUDA nem testou NVENC. A matriz anterior de CUDA/NVENC é um registro de testes no sandbox OpenCode, não desta execução do GitHub Actions. O novo caminho ONNX CUDA ainda precisa de execução real com os modelos de detecção.
- O ambiente `venv_omnivoice` permanece como trilha separada: usa versões diferentes de `transformers` e precisa de um plano de instalação PyTorch próprio.

**Próximo passo:** executar o instalador opcional no host Linux NVIDIA, conferir a saída da sonda CUDA e testar a sessão ONNX com os modelos reais. Depois validar um fluxo de renderização completo e a trilha OmniVoice.
