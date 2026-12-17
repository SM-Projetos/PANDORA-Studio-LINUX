# Sincronização segura com o PANDORA original

Este fork adapta o PANDORA Studio para Linux e acompanha o repositório original
[Suaviiiii/PANDORA-Studio](https://github.com/Suaviiiii/PANDORA-Studio). A sincronização
deve preservar as alterações Linux, permitir revisão e nunca atualizar a branch estável diretamente
sem testes.

## Princípios

- **Não sincronizar diretamente em `main`.** Toda atualização entra primeiro em uma branch temporária.
- **Não usar `git push --force` nem rebase destrutivo** sobre branches compartilhadas.
- **Não aceitar conflitos automaticamente.** Conflitos em código, dependências, instalador ou renderização exigem revisão.
- **Não apagar nem sobrescrever dados do usuário.** Projetos, configurações, modelos, credenciais e logs ficam fora do processo de integração.
- **Manter adaptações Linux pequenas e identificáveis.** Preferir abstrações de plataforma e commits focados; evitar alterar código comum se uma camada específica resolver.
- **Executar CI e testes do host.** CI não substitui teste real com navegador, áudio, GPU/NVENC e fluxo completo.
- **Só integrar em `main` após revisão humana.**

## Configuração inicial (uma vez)

Na cópia local do fork:

```sh
git remote -v
git remote add upstream https://github.com/Suaviiiii/PANDORA-Studio.git
git fetch origin
git fetch upstream
git remote -v
```

Se `upstream` já existir, não execute `git remote add` novamente. Confira a URL com
`git remote get-url upstream`.

Confirme a branch principal do original antes de sincronizar:

```sh
git remote show upstream
```

Este guia usa `upstream/main`; se o repositório original usar outra branch padrão, substitua `main`
nos comandos abaixo pela branch confirmada.

## Atualização de rotina

1. Confira se a cópia local está limpa e atualizada.
2. Busque os commits de ambos os remotos.
3. Crie branch de integração a partir da versão Linux estável.
4. Faça merge do upstream nessa branch — assim os commits Linux são preservados e conflitos ficam visíveis.
5. Revise o diff, resolva conflitos manualmente e execute os testes.
6. Abra PR para `main`; não faça merge antes da aprovação dos testes e da revisão.

```sh
git status --short
git fetch origin
git fetch upstream
git switch main
git pull --ff-only origin main
git switch -c integracao/upstream-AAAA-MM-DD
git merge --no-commit --no-ff upstream/main
```

Substitua `AAAA-MM-DD` pela data atual. Se o merge terminar sem conflitos, ainda não confirme o commit:
revise o resultado e rode os testes. Se houver conflito, resolva arquivo por arquivo e confira
`git status` e `git diff --check`.

### Revisão antes de concluir

```sh
git diff --stat
git diff --check
git diff --name-only
python3 -m compileall -q pandora gpu instalador ferramentas testes
sh -n ABRIR_PANDORA.sh
sh -n testes/verificar_host_linux.sh
python3 -m unittest testes.test_plataforma testes.test_placa testes.test_instalador_linux
python3 ferramentas/auditar_separacao.py --sem-servidor
python3 -m unittest testes.test_separacao
```

Se a venv estiver instalada, prefira `.venv/bin/python` no Linux. O workflow de CI instala dependências
e roda os testes básicos em um runner Ubuntu. Ele não valida GPU real nem captura do Chrome com o
sandbox do desktop.

Depois dos testes, finalize o merge somente na branch de integração e envie-a:

```sh
git add -A
git commit -m "Merge upstream PANDORA after Linux regression checks"
git push -u origin integracao/upstream-AAAA-MM-DD
```

Abra um Pull Request de `integracao/upstream-AAAA-MM-DD` para `main`. Faça o merge do PR apenas
depois da revisão e de todos os checks. Não use force push.

## Se algo falhar

- **Conflito em adaptação Linux:** compare o comportamento original e o Linux; preserve ambos por
  abstração/condição de plataforma quando possível.
- **Teste quebrado após atualização:** identifique se a mudança upstream alterou contrato, dependência
  ou comportamento; crie teste de regressão antes de corrigir.
- **Falha só no host:** anexe logs do diagnóstico e do script de aceitação; não declare a atualização
  validada apenas porque CI passou.
- **Atualização grande ou estrutural:** divida em vários PRs/commits pequenos, se possível.

## Limites do processo

Este documento descreve um fluxo manual, seguro e revisável. A CI automatiza testes, mas ainda não
faz merge automático do upstream. Automatizar sincronização por bot só deve ser considerado depois
que os testes de regressão estiverem estáveis e o fluxo de revisão tiver sido validado na prática.
