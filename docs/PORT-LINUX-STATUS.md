# Status do Port Linux - PANDORA Studio

## Tabela de Rastreamento de Componentes

| Componente | Arquivos Envolvidos | Bloqueio Encontrado | Alternativa Investigada | Teste Necessário | Estado |
|------------|---------------------|---------------------|------------------------|------------------|--------|
| Python / dependências | `pandora/nucleo/`, `requirements.txt` | - | - | - | ⬜ Não iniciado |
| Node.js / interface | `interface/`, `motor_html/` | - | - | - | ⬜ Não iniciado |
| FFmpeg | `gpu/`, `pandora/nucleo/` | - | - | - | ⬜ Não iniciado |
| GPU NVIDIA (PyTorch CUDA) | `gpu/render_gpu.py`, `gpu/whisper_gpu.py` | - | - | - | ⬜ Não iniciado |
| GPU AMD/Intel | `gpu/`, `gpu/` | - | - | - | ⬜ Não iniciado |
| Servidor Web | `pandora/nucleo/servidor/` | - | - | - | ⬜ Não iniciado |
| Interface Web/React | `interface/`, `pandora/web/` | - | - | - | ⬜ Não iniciado |
| Motor HTML/Playwright | `motor_html/`, `interface/` | - | - | - | ⬜ Não iniciado |
| Caminhos do sistema | `pandora/nucleo/caminhos.py` | - | - | - | ⬜ Não iniciado |
| Inicialização/servidor | `PANDORA.pyw`, `pandora/nucleo/servidor/` | - | - | - | ⬜ Não iniciado |
| Arquitetura multiplataforma | `AGENTS-PORT-LINUX.md` | - | - | - | ⬜ Não iniciado |
| Instalador Linux | `instalador/` | - | - | - | ⬜ Não iniciado |
| Fluxo completo de vídeo | `criar_projeto`, `produzir`, `linha_gravar` | - | - | - | ⬜ Não iniciado |

## Inventário do Ambiente Atual

**Distribuição:** `$(lsb_release -a 2>/dev/null || cat /etc/os-release 2>/dev/null || uname -a)`
**Kernel:** `$(uname -r)`
**Máquina:** `$(uname -m)`

### Dependências Python
- `python3 --version`: `$(python3 --version 2>&1)`
- `pip list | grep -E "pywebview|python-dotenv|requests|ffmpeg-python|psutil"`: `$(pip list 2>/dev/null | grep -E "pywebview|python-dotenv|requests|ffmpeg-python|psutil" || echo "nenhum desses pacotes instalado")`

### Dependências Node.js
- `node --version`: `$(node --version 2>&1)`
- `npm --version`: `$(npm --version 2>&1)`

### FFmpeg
- `ffmpeg -version 2>&1 | head -5`: `$(ffmpeg -version 2>&1 | head -5 || echo "ffmpeg não encontrado")`

### GPU
- `nvidia-smi`: `$(nvidia-smi 2>&1 || echo "nvidia-smi não disponível")`
- `lspci | grep -i vga`: `$(lspci | grep -i vga 2>&1 || echo "lspci não disponível")`

### Diretórios XDG
- `echo "XDG_DATA_HOME: $XDG_DATA_HOME"`
- `echo "XDG_CONFIG_HOME: $XDG_CONFIG_HOME"`
- `echo "XDG_CACHE_HOME: $XDG_CACHE_HOME"`

---

*Documento criado para rastrear o port Linux do PANDORA Studio.*
*Para ser preenchido conforme as auditorias são realizadas.*