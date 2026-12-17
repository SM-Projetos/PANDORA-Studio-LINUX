# Auditoria inicial: isolamento das adaptações Linux

**Escopo:** leitura da branch `main` do fork em 17/12/2026. Esta é uma inspeção estática inicial, não uma execução completa do aplicativo. O objetivo é mapear pontos de acoplamento Windows/Linux antes de reorganizar código.

## Resumo

A portabilidade já possui uma camada de plataforma (`pandora/nucleo/plataforma.py`) e separação entre código do programa e dados do usuário (`pandora/nucleo/caminhos.py`). Isso é uma boa base. Ainda há configurações e componentes que precisam ser revistos para evitar que o caminho Linux dependa de defaults Windows ou que a sincronização upstream espalhe condicionais pelo núcleo.

**Não mover arquivos nem refatorar em lote com base apenas nesta auditoria.** Cada ponto precisa de teste e commit focado.

## Achados verificados

### P1 — Default do Python de GPU ainda usa caminho Windows

Arquivo: `pandora/nucleo/config.py`

O padrão de `python_gpu` aponta para:

```python
"python_gpu": str(RAIZ / "runtime" / "venv_gpu" / "Scripts" / "python.exe")
```

No Linux, o caminho típico do virtualenv é `runtime/venv_gpu/bin/python`. A camada de plataforma já fornece `python_do_venv()`, mas este default não a utiliza.

**Risco:** o render ou subprocesso de GPU pode tentar executar um caminho inexistente no Linux, dependendo de como a configuração é consumida e se o usuário definiu override.

**Correção sugerida:** derivar o executável do sistema por helper de plataforma e preservar o default Windows. Adicionar teste unitário que avalie ambos os sistemas sem depender de GPU física. Antes de alterar, mapear todos os usos da chave `python_gpu` e confirmar se `RAIZ/runtime/venv_gpu` é a pasta esperada em ambos os sistemas.

### P1 — Worker de render ainda carrega pressupostos Windows na documentação e fallback

Arquivo: `gpu/render_gpu.py`

O cabeçalho descreve decode via `d3d11va` e codificador AMD `h264_amf`. O código atual já permite receber `PANDORA_HWACCEL` e `PANDORA_CODIFICADOR`, e usa `d3d11va` como default apenas no Windows; no Linux o default é vazio.

**Risco:** comentários e instruções de manutenção desatualizados podem induzir agentes a reintroduzir opções Windows ou assumir AMF/NVENC universal. O worker precisa continuar independente do pacote `pandora` e receber decisões de plataforma do chamador.

**Correção sugerida:** atualizar a documentação do worker para descrever Windows e Linux separadamente, sem alterar lógica antes de validar os fluxos de decode reais. Cobrir em testes os ambientes Windows (D3D11VA), Linux NVIDIA (CUDA decode quando suportado) e Linux sem aceleração (CPU explícita/aviso).

### P2 — A camada de plataforma existe, mas precisa ser tratada como contrato

Arquivo: `pandora/nucleo/plataforma.py`

Já centraliza deteção de OS, caminho do Python no venv, nome do Node, padrões de Chrome Headless Shell e decisão de HWAccel. Algumas funções são explicitamente descritas como hipóteses ainda dependentes de teste no host.

**Risco:** novos commits upstream podem introduzir chamadas diretas a APIs ou caminhos Windows fora dessa camada, tornando o port frágil e espalhado.

**Correção sugerida:** criar teste/auditoria estática que procure padrões Windows-only nos módulos de runtime principais e exija revisão manual quando surgirem novos resultados. Não bloquear o build por ocorrências legítimas em instaladores ou caminhos Windows já preservados.

### P2 — Separação entre programa e dados é boa, mas atualização deve protegê-la

Arquivo: `pandora/nucleo/caminhos.py`

O código distingue `PROGRAMA` dos dados, resolve `PANDORA_DADOS` ou `config.json:pasta_dados`, e falha se a pasta configurada não existe. Isso é uma proteção útil contra uma pasta de dados incorreta virar uma instalação aparentemente vazia.

**Risco:** um futuro instalador/update pode escrever arquivos do programa na pasta de dados ou copiar/apagar dados durante atualização.

**Correção sugerida:** documentar como requisito de atualização: atualizar somente a árvore do programa e nunca apagar/migrar `projetos/`, `config.json`, modelos, vozes, cache ou bibliotecas sem operação explícita e backup.

## Matriz inicial de responsabilidade

| Área | Regra desejada | Situação observada | Próximo passo |
|---|---|---|---|
| Deteção de OS e paths | Um helper de plataforma | Helper existente | Expandir testes de contrato |
| Configuração Python GPU | Caminho por OS | Default Windows fixo em config | Corrigir com teste |
| Worker render | Recebe encoder/decode do chamador | Env vars já usadas; docs Windows-centric | Atualizar docs e validar decode |
| Dados do usuário | Fora da atualização do programa | Separação explícita em caminhos.py | Adicionar teste de preservação |
| Navegador headless | Resolver binário por OS | Padrões já centralizados | Teste real no host, sem `--no-sandbox` |
| Integração upstream | Mudanças revisáveis e testadas | Guia + CI em branch de infraestrutura | Validar CI e criar PR |

## Plano de execução sugerido

1. Mapear usos de `python_gpu` e confirmar o diretório do venv GPU em Windows/Linux.
2. Corrigir o default da configuração com helper de plataforma; criar teste isolado para os dois sistemas.
3. Atualizar comentários do worker render e criar teste que verifique variáveis de ambiente recebidas.
4. Adicionar auditoria estática de referências Windows-only aos arquivos críticos, com lista de exceções revisadas.
5. Rodar CI; corrigir falhas e só então abrir PR para `main`.
6. Testar no host CachyOS: inicialização, Chrome headless sem desativar sandbox, áudio, render curto NVIDIA/NVENC e preservação de projeto existente.

## Limitações

- Não foi executado o programa local nem uma renderização real nesta auditoria.
- Não foi validado hardware AMD/Intel nem decode VAAPI/ROCm.
- O default `python_gpu` é um achado estático confirmado; impacto em runtime ainda depende do caminho de execução e de overrides da configuração.
- Não foi criada nesta etapa nenhuma alteração de código na branch estável.
