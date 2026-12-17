# PANDORA no Linux — instalação manual (em construção)

Este guia cobre o **port Linux**. A versão Windows continua com `INSTALAR_PANDORA.bat` e `instalador/instalar.ps1` — não os troque nem os rode no Linux.

**Regra de ouro:** nada de `sudo pip`, `sudo` no processo do PANDORA, driver instalado por aqui, SELinux/AppArmor/firewall desligado. Se um passo pedir senha ou privilégio, **pare e pergunte**.

## 1. Diagnóstico (primeiro, sem instalar nada)

```sh
python3 instalador/diagnosticar_linux.py
```

Ele só lê: distribuição, kernel, sessão gráfica, Python, Node, FFmpeg (com os encoders que realmente existem), placa, driver, memória livre, disco e se já há um `.venv`. Não escreve nada a menos que você passe `--json arquivo.json`. Guarde essa saída ao pedir ajuda.

## 2. Ambiente Python isolado

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Isso vai na pasta `.venv` (ignorada pelo Git). **Nunca** instale esses pacotes no Python do sistema.

### 2.1. Ambiente GPU NVIDIA (opcional)

Depois de criar a `.venv`, execute:

```sh
.venv/bin/python instalador/instalar_gpu_linux.py
```

O instalador pede confirmação antes de baixar os pacotes. Cria `runtime/venv_gpu` isolado e instala PyTorch 2.9.1+cu128, ONNX Runtime GPU 1.26.0 e as dependências de processamento. No final, executa um cálculo CUDA real na placa.

**Pré-requisitos:** Linux x86_64, Python 3.11–3.14 e driver NVIDIA já instalado e funcional. O script não instala/atualiza drivers, CUDA do sistema nem pacotes globais. Se encontrar um ambiente existente incompatível ou se o teste falhar, preserva os arquivos para inspeção; não apaga nem recria automaticamente.

Este passo cobre os workers GPU NVIDIA. O ambiente OmniVoice e a captura de quadros do Chrome têm etapas próprias e não são instalados por esse comando.

## 3. FFmpeg com aceleração de placa

O `imageio-ffmpeg` usado por padrão no Linux (`ffmpeg` 7.0.2 estático) **não traz NVENC/VAAPI/AMF**. O PANDORA não cai para a CPU em silêncio: `codificador()` confirma o encoder e falha com o motivo.

Se o diagnóstico mostrar um FFmpeg do sistema com `h264_nvenc` (NVIDIA) ou `h264_vaapi` (AMD/Intel), aponte-o em `config.json` (na pasta de dados, por padrão a própria pasta do programa):

```json
{ "ffmpeg_exe": "/usr/bin/ffmpeg" }
```

Troque `/usr/bin/ffmpeg` pelo caminho mostrado no diagnóstico. A escolha é sua e explícita — o PANDORA não troca sozinho.

## 4. Node e Chrome do motor HTML

O motor de motion precisa de Node 22 e do `chrome-headless-shell`. Baixe **somente de fontes oficiais** e valide a integridade quando houver sha publicado:

- Node: `https://nodejs.org/dist/` (verifique com `SHASUMS256.txt`).
- Chrome sem janela: `playwright-core` 1.65.1 / `npx playwright install chromium-headless-shell`.

O PANDORA procura o Chrome em `.venv`-equivalente `runtime/ms-playwright` e `~/.cache/ms-playwright` (ou `$XDG_CACHE_HOME/ms-playwright`), e o Node em `runtime/node/bin/node` ou no `PATH`. Instalação reproduzível automatizada: **pendente**.

Se o navegador não abrir por falta de user namespaces (erro `No usable sandbox!`), **não** contorne com `--no-sandbox`: isso desarma a segurança. Use outro ambiente ou peça orientação.

## 5. Abrir o estúdio

```sh
./ABRIR_PANDORA.sh
```

O launcher usa o Python do `.venv`, deixa o servidor escolher a porta (4330–4339), confere instância duplicada e abre a interface no navegador padrão (sem WebView2: ele não existe no Linux). Erros aparecem como texto no terminal.

Para criar atalho de área de trabalho, copie `instalador/pandora.desktop` para `~/.local/share/applications/` e **ajuste `Exec=` e `Icon=`** para o caminho real da pasta. Nada é instalado automaticamente.

## 6. Dados e desinstalação

Projetos, configuração, modelos e logs ficam na pasta de dados (padrão: a pasta do programa; ou onde `PANDORA_DADOS` / `pasta_dados` apontar). Ao desinstalar, **apague só o programa** — mantenha `projetos/`, `config.json`, `vozes/`, `biblioteca/` e o `.venv` se quiser voltar. Nenhuma migração de dados é feita automaticamente.

## 7. O que ainda não é suportado

- GPU AMD/Intel no Linux (ROCm/VA-API sem teste de hardware aqui).
- Captura de quadros do motor HTML num desktop Linux real (pendente; o sandbox usado na auditoria bloqueia user namespaces).
- Instalador automático com download de modelos e verificação de hash (o diagnóstico e o launcher já existem).
- Janela própria com bandeja do sistema (no Linux abre no navegador).

Estado detalhado, com comandos executados e resultados: `docs/PORT-LINUX-STATUS.md`.
