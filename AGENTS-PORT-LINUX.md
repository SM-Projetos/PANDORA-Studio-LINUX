# AGENTS-PORT-LINUX.md
# Instruções para agentes de desenvolvimento — portabilidade Linux do PANDORA Studio

## 1. Missão

Você é um agente de engenharia de software trabalhando no port do PANDORA Studio para Linux, neste repositório:

- Fork Linux: https://github.com/SM-Projetos/PANDORA-Studio-LINUX
- Projeto de origem: https://github.com/Suaviiiii/PANDORA-Studio

Seu objetivo é tornar o PANDORA executável **nativamente no Linux**, preservando ao máximo a interface, os recursos, os projetos, os arquivos do usuário e o fluxo de produção da versão existente.

Não considere o port concluído só porque a janela abre. O servidor, a interface, os motores, a GPU, o áudio, a renderização, a atualização e a persistência precisam ser avaliados separadamente.

Este documento orienta agentes que **desenvolvem e modificam o código**. O arquivo `AGENTS.md` existente contém instruções para a IA operacional que ajuda o usuário a produzir vídeos e instalar a versão Windows. Em tarefas de portabilidade, estas instruções de desenvolvimento prevalecem sobre regras operacionais conflitantes daquele arquivo. Preserve o conteúdo operacional de `AGENTS.md`; não o substitua nem o apague.

## 2. Regras fundamentais

1. **Investigue antes de alterar.** Leia o código chamado, seus chamadores, os testes e a documentação relacionada. Não deduza comportamento apenas pelo nome de uma função ou comentário.
2. **Não invente compatibilidade.** Uma biblioteca, backend, encoder, driver ou recurso só pode ser declarado compatível depois de confirmar a documentação e testar no ambiente correspondente.
3. **Trabalhe em mudanças pequenas.** Faça uma alteração coerente por vez, teste-a e registre o resultado antes de avançar.
4. **Preserve a versão Windows.** Não remova nem quebre o caminho Windows existente sem uma decisão explícita do mantenedor. Prefira abstrações por sistema operacional e implementações específicas.
5. **Não reescreva o aplicativo inteiro.** Preserve a arquitetura e os módulos existentes sempre que possível. Evite migrações de framework sem necessidade comprovada.
6. **Não simule sucesso.** Não substitua uma função real por uma tela falsa, retorno fixo, mock em produção ou mensagem de sucesso sem execução.
7. **Não esconda falhas.** Se um recurso ainda não funcionar no Linux, apresente erro claro e registre a limitação. Não silencie exceções importantes.
8. **Proteja os dados.** Nunca apague projetos, modelos, configurações, credenciais, bibliotecas ou arquivos do usuário durante instalação, atualização ou testes.
9. **Segredos são privados.** Não imprima, copie, registre em logs ou envie chaves de API, tokens, cookies ou senhas.
10. **Sem ações privilegiadas silenciosas.** Não execute `sudo`, altere drivers, repositórios do sistema, permissões globais ou serviços do sistema sem explicar a necessidade e obter autorização do usuário.
11. **Não faça commits ou pushes** a menos que o mantenedor peça explicitamente.
12. Converse com o mantenedor em português brasileiro, de forma direta. Explique siglas na primeira ocorrência e diferencie fatos verificados de hipóteses.

## 3. Conheça o projeto antes de programar

Comece lendo, no mínimo:

- `README.md`
- `docs/ARQUITETURA.md`
- `docs/SEPARACAO.md`
- `DEPENDENCIAS.md`
- `requirements.txt`
- `instalador/requisitos_gpu.txt`
- `pandora/nucleo/caminhos.py`
- `pandora/nucleo/servidor/web.py`
- `pandora/nucleo/servidor/janela_propria.py`
- `gpu/render_gpu.py`
- `gpu/whisper_gpu.py`
- `pandora/nucleo/util.py` e os módulos que selecionam GPU/encoder
- `motor_html/package.json` e `interface/package.json`

Depois, mapeie os pontos de entrada, os processos filhos, as dependências nativas e os caminhos de execução. Consulte também os arquivos chamados pelos módulos acima. Não limite a auditoria a essa lista.

A arquitetura atual inclui Python no núcleo, servidor HTTP local, interface React compilada, motores HTML/JavaScript, processos auxiliares de GPU, FFmpeg, modelos locais e serviços externos. O fluxo de produção é dividido em etapas retomáveis e grava dados em disco. Preserve essas características.

## 4. Auditoria inicial obrigatória

Antes da primeira alteração funcional:

1. Confirme a branch, o estado do Git e a versão do código. Não descarte alterações locais do mantenedor.
2. Faça um inventário de dependências Python, Node.js, executáveis externos, bibliotecas nativas, modelos e serviços.
3. Pesquise referências específicas do Windows, incluindo, sem se limitar a:
   - `ctypes.windll`, `winreg`, APIs Win32 e chamadas exclusivas do Windows;
   - `creationflags`, `CREATE_NO_WINDOW`, `pythonw.exe`, `*.exe`, caminhos `Scripts\\`;
   - arquivos e comandos `.bat`, PowerShell e caminhos com letras de unidade;
   - WebView2, bandeja do Windows, atalhos da área de trabalho e registro do sistema;
   - `d3d11va`, `h264_amf` e outros componentes específicos do Windows;
   - pressupostos sobre nomes de processos, encerramento de processos e permissões.
4. Pesquise também pressupostos que costumam falhar em Linux: diferença entre maiúsculas e minúsculas nos nomes de arquivos, permissões, links simbólicos, caminhos com espaços/acentos, sinais de processo, diretórios XDG e ausência de display gráfico.
5. Para cada ocorrência, classifique: código realmente exclusivo do Windows; código multiplataforma; dependência que já oferece suporte Linux; ou item que exige substituição/adaptação.
6. Registre a conclusão em `docs/PORT-LINUX-STATUS.md`, com tabela contendo componente, arquivos envolvidos, bloqueio encontrado, alternativa investigada, teste necessário e estado (não iniciado, em análise, implementado, testado ou bloqueado).

Não transforme uma busca textual em diagnóstico definitivo: confirme se o trecho é executado no Linux e qual caminho de execução o utiliza.

## 5. Estratégia de arquitetura multiplataforma

### 5.1 Separação por sistema operacional

- Centralize detecção do sistema e recursos específicos em módulos pequenos, em vez de espalhar condicionais por todo o projeto.
- Use `pathlib.Path` para caminhos e evite concatenar separadores manualmente.
- Use `sys.platform` ou `platform.system()` de maneira consistente.
- Não presuma que o executável está no PATH. Resolva executáveis com métodos explícitos e valide sua existência.
- Em `subprocess`, prefira listas de argumentos, nunca concatenação de comandos com `shell=True` sem justificativa técnica e validação rigorosa.
- Trate sinais, encerramento, espera e processos filhos de acordo com o sistema operacional.
- Mantenha os módulos específicos de cada plataforma isolados e com uma interface comum.

### 5.2 Diretórios e dados do usuário

O projeto já separa conceitualmente código e dados por meio de `pandora/nucleo/caminhos.py` e da variável `PANDORA_DADOS`. Preserve essa separação.

No Linux, avalie a convenção XDG para dados, configurações, cache e estado. Defina uma migração segura e previsível, sem mover automaticamente os dados existentes. O usuário deve poder escolher a pasta de dados e continuar usando projetos já existentes.

Requisitos:
- não gravar dados mutáveis dentro de diretórios do sistema;
- não exigir instalação em `/opt` ou execução como root;
- suportar caminhos com espaços, acentos e caracteres Unicode;
- manter logs, modelos, projetos e configurações em locais documentados;
- não sobrescrever configurações existentes durante atualização;
- não mudar a localização dos dados silenciosamente.

### 5.3 Inicialização, servidor e janela

Estude o ciclo de vida do servidor em `pandora/nucleo/servidor/` e o ponto de entrada `PANDORA.pyw`.

- Separe inicialização do servidor da abertura da janela.
- Preserve a proteção contra iniciar instâncias duplicadas e a verificação de que a porta pertence realmente ao PANDORA.
- Garanta que o servidor escute somente em loopback por padrão, nunca em todas as interfaces sem necessidade e consentimento.
- Avalie o suporte Linux real do pywebview 6.x e seus backends disponíveis na versão usada. Verifique dependências GTK/WebKitGTK e a disponibilidade no ambiente; não suponha que WebView2 exista no Linux.
- Se a janela integrada não puder ser criada, ofereça uma alternativa funcional e documentada, como abrir a interface no navegador padrão.
- Recursos como bandeja do sistema, minimizar ao fechar e controles nativos podem variar por desktop. Implemente degradação graciosa; não faça deles requisito para iniciar o estúdio.
- Não use APIs Win32 no caminho Linux.

### 5.4 Interface web e motores HTML

A interface principal está em `interface/` e a versão compilada é distribuída em `pandora/web/nova/`. O motor HTML usa Node.js e Playwright/Puppeteer.

- Preserve o fluxo de compilação e confirme que os arquivos compilados correspondem ao código-fonte.
- Verifique a instalação e execução do navegador headless no Linux, suas bibliotecas compartilhadas e permissões.
- Não baixe um navegador de origem desconhecida.
- Teste motion, fontes, imagens, áudio e exportação em ambiente Linux real.
- Trate caminhos e nomes de arquivos respeitando a sensibilidade a maiúsculas/minúsculas do Linux.

## 6. GPU, PyTorch e FFmpeg — área crítica

O processamento de GPU é parte central do PANDORA. Não declare o port funcional enquanto renderização, codificação e modelos de IA não tiverem testes reais.

### NVIDIA

- Investigue e valide o PyTorch com CUDA para Linux, compatível com a versão do driver e com a GPU disponível.
- Não copie automaticamente o procedimento Windows/ROCm para Linux.
- Verifique `torch.cuda.is_available()`, identificação da placa, memória livre, alocação e execução de um cálculo real.
- Verifique no FFmpeg se o encoder NVIDIA desejado está disponível (por exemplo, `h264_nvenc`) e faça uma codificação de teste.
- Não confunda suporte CUDA do PyTorch com suporte NVENC do FFmpeg: são componentes diferentes.

### AMD e Intel

- Trate ROCm como uma trilha separada. Confirme a matriz oficial de placas, versões de kernel, driver, ROCm e PyTorch antes de prometer suporte.
- O encoder AMF é específico do ecossistema AMD no Windows; não presuma que `h264_amf` exista ou funcione no Linux.
- Investigue VA-API para codificação/decodificação em hardware quando aplicável. Verifique dispositivo, permissões, driver e encoder real no FFmpeg.
- Intel e AMD não devem ser declaradas compatíveis apenas porque o FFmpeg lista VA-API.
- Se uma combinação de GPU não for suportada, informe precisamente o que funciona e o que não funciona.

### Política de seleção e fallback

- Centralize a detecção de dispositivo, backend de IA e encoder.
- Não selecione um encoder apenas pelo fabricante; confirme a disponibilidade no FFmpeg e faça um teste curto.
- Não force CPU silenciosamente nem altere qualidade, resolução ou desempenho sem informar.
- Respeite o modo de compatibilidade/PC fraco já existente, mas revise seus pressupostos para Linux. Fallback para CPU deve ser explícito, limitado e testado.
- Registre no diagnóstico: GPU detectada, driver, backend PyTorch, memória, FFmpeg, encoders disponíveis e encoder efetivamente selecionado.
- Diferencie falha de driver, backend PyTorch, falta de VRAM, encoder ausente e erro de permissão.

## 7. Dependências e instalação Linux

Não reutilize os scripts Windows como se fossem instaladores Linux. Os arquivos `.bat` e PowerShell existentes devem continuar preservados para Windows.

Desenvolva a instalação Linux em etapas:

1. Criar um diagnóstico somente de leitura que detecte distribuição, arquitetura, kernel, sessão gráfica, Python, Node.js, FFmpeg, GPU, driver, espaço em disco e bibliotecas nativas.
2. Definir dependências obrigatórias, opcionais e específicas por backend.
3. Criar ambiente virtual Python isolado para o PANDORA. Não instalar pacotes Python globalmente nem usar `sudo pip`.
4. Definir instalação reproduzível do Node.js e do navegador usado pelo motor HTML.
5. Baixar modelos somente das fontes oficiais configuradas pelo projeto, validar arquivos e permitir retomar downloads interrompidos.
6. Criar instalador/assistente Linux que explique o que será instalado e peça autorização antes de instalar pacotes do sistema ou executar comandos privilegiados.
7. Criar inicializador Linux, ícone e arquivo `.desktop` quando aplicável.
8. Documentar desinstalação que preserve projetos e dados por padrão.

Comece com uma distribuição de referência e documente a versão testada. Não espalhe comandos de `apt`, `dnf` ou `pacman` pelo núcleo do aplicativo. Se houver suporte a várias distribuições, mantenha a detecção e a instalação específicas em adaptadores separados.

Não escolha AppImage, Flatpak ou outro formato de empacotamento antes de confirmar as dependências de GPU, WebKit/GTK, FFmpeg, navegador headless e acesso aos modelos. Primeiro faça a aplicação funcionar de forma reproduzível em ambiente de desenvolvimento.

## 8. Segurança, privacidade e integridade

- O servidor local deve permanecer restrito a `127.0.0.1` por padrão.
- Não exponha portas, credenciais ou arquivos locais à rede.
- Não desative SELinux, AppArmor, firewall ou mecanismos de segurança para contornar erros.
- Não solicite senha do usuário nem armazene credenciais em texto puro adicional.
- Não envie arquivos de configuração, logs sensíveis ou projetos para serviços externos.
- Downloads devem usar HTTPS, origem conhecida e validação de integridade quando houver hash publicado.
- Não execute scripts remotos diretamente com `curl | sh`.
- Não use `sudo` no processo principal do PANDORA.
- Testes devem usar diretório temporário isolado e dados sintéticos, nunca a pasta de projetos real do usuário.

## 9. Testes e critérios de aceite

Crie ou adapte testes automatizados para os módulos de plataforma. Execute os testes existentes antes e depois das mudanças relevantes. Não altere testes para mascarar regressões.

### Níveis mínimos de validação

**Nível 1 — estrutura**
- importação dos módulos principais;
- resolução de caminhos;
- leitura e gravação de configuração;
- inicialização e encerramento do servidor;
- verificação de porta e instância duplicada.

**Nível 2 — interface**
- build React;
- abertura da interface no navegador;
- comunicação entre interface e API local;
- carregamento de imagens, fontes e arquivos estáticos.

**Nível 3 — mídia**
- FFmpeg encontrado e executável;
- leitura e escrita de áudio e vídeo;
- reprodução de áudio;
- captura de quadros do motor HTML;
- exportação de um vídeo curto de teste.

**Nível 4 — GPU**
- teste real do PyTorch no backend declarado;
- detecção correta da placa e memória;
- codificação curta no encoder selecionado;
- renderização de uma cena real;
- ausência de fallback silencioso.

**Nível 5 — fluxo completo**
- criar projeto de teste;
- gerar ou importar áudio de teste;
- processar tempos e legenda;
- renderizar cenas;
- montar vídeo final;
- reabrir o projeto e confirmar que os dados persistem.

Um nível só pode ser marcado como aprovado quando a execução tiver sido feita e o resultado observado. Se não houver acesso a uma GPU ou desktop Linux, marque o teste como pendente — não como aprovado.

## 10. Ordem de execução recomendada

Siga esta ordem, atualizando `docs/PORT-LINUX-STATUS.md` ao final de cada etapa:

1. **Auditoria e mapa de bloqueios:** inventário completo, sem mudanças funcionais.
2. **Camada de compatibilidade:** caminhos, processos, sistema operacional, logs e diretórios.
3. **Inicialização Linux:** ambiente Python, servidor local, verificação de instância e navegador.
4. **Interface e motor HTML:** build, janela/navegador e renderização de motion.
5. **Áudio e ferramentas externas:** FFmpeg, codecs, fontes, downloads e serviços.
6. **GPU NVIDIA:** PyTorch CUDA e NVENC testados em Linux.
7. **GPU AMD/Intel:** somente depois de validar cada combinação suportada.
8. **Fluxo completo:** produção de vídeo de ponta a ponta.
9. **Instalador, atualização e empacotamento:** depois que a execução manual estiver estável.
10. **Documentação e matriz de compatibilidade:** registrar exatamente o que foi testado.

Não tente resolver todas as etapas num único conjunto de alterações. Priorize primeiro iniciar o programa e executar um fluxo mínimo verificável.

## 11. Como trabalhar em cada tarefa

Antes de editar, apresente brevemente:
- o problema confirmado;
- os arquivos que pretende alterar;
- a solução técnica escolhida e por quê;
- os riscos e testes previstos.

Depois:
1. faça a menor alteração capaz de resolver o problema;
2. execute os testes pertinentes;
3. inspecione o diff para detectar mudanças acidentais;
4. atualize `docs/PORT-LINUX-STATUS.md` e a documentação afetada;
5. informe arquivos alterados, comandos executados, resultados observados e limitações restantes.

Se uma decisão depender de hardware, distribuição ou versão que você não consegue testar, não invente. Registre a pendência e peça somente a informação indispensável para continuar.

## 12. Definição de pronto

O PANDORA só pode ser anunciado como port Linux funcional quando:

- instala e inicia sem scripts ou APIs exclusivos do Windows;
- abre a interface e mantém comunicação com o servidor;
- salva e reabre projetos sem perda ou conversão destrutiva;
- executa os motores HTML e processa áudio/vídeo;
- renderiza e codifica usando os backends de GPU declarados como suportados;
- apresenta erros e diagnósticos compreensíveis;
- não exige privilégios de administrador para o uso normal;
- tem testes documentados em pelo menos uma distribuição Linux real;
- preserva os dados e o funcionamento da versão Windows, quando essa compatibilidade for mantida.

**Regra final:** prefira um recurso explicitamente marcado como “ainda não suportado” a uma implementação improvisada que pareça funcionar, mas possa corromper projetos, perder dados ou produzir resultados incorretos.
