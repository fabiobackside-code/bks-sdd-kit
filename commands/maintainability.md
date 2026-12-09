---
description: Inventaria as aplicações de app/, gera um parecer de manutenibilidade por aplicação e o documento único de fundamentação do projeto.
argument-hint: "[opcional: nomes das aplicações a avaliar] [--resume]"
---

Avalia a manutenibilidade das aplicações concretas do projeto (APIs, Workers, Web Services,
componentes, SDKs, scripts SQL) e atualiza a fundamentação teórica e técnica que as sustenta. Use a
skill `bks-maintainability-review` para tudo que vem abaixo: persona, rubrica, critérios por stack
e templates estão nela.

Argumento: $ARGUMENTS, os nomes das aplicações a avaliar. Vazio avalia todas. Com `--resume`,
retoma a execução interrompida (passo 0.1).

Os scripts abaixo rodam sem modelo e moram em `${CLAUDE_PLUGIN_ROOT}/scripts/`. Neste texto,
`app_map.py` é `python ${CLAUDE_PLUGIN_ROOT}/scripts/app_map.py`.

Faça, nesta ordem:

0. **Onde está.** Este comando roda no repositório de um projeto: precisa de `STATUS.md` na raiz.
   Aberto na raiz do vault (`repos/` presente), pergunte qual projeto e pare. Se `app/` não existir
   ou não tiver código, diga isso e pare. Não há o que avaliar.

   **0.1 Retomada.** Rode `app_map.py run show .`. Com `--resume` e execução aberta, avalie só as
   aplicações pendentes, pule para o passo 3 e siga. Sem `--resume` e com execução aberta, mostre
   o que falta e pergunte: retomar, ou descartar com `app_map.py run discard .` e começar de novo.
   Com `--resume` e sem execução aberta, diga isso e siga do passo 1.

1. **Inventário.** Rode `app_map.py inventory .`, confira com a seção Detecção de cada arquivo em
   `${CLAUDE_PLUGIN_ROOT}/skills/bks-maintainability-review/stacks/` e mostre a tabela:

   ```
   Aplicação        Stack   Tipo          Raiz
   pedidos-api      .NET    API           app/Pedidos.Api/Pedidos.slnx
   db-scripts       SQL     Scripts SQL   app/db/
   front-web        Node    —             app/front/   stack sem critérios
   ```

2. **Pergunte antes de gastar.** Pare e pergunte, uma pergunta por vez, quando houver:
   - tipo indeterminado;
   - stack sem arquivo em `stacks/`: pular a aplicação, ou avaliar só com a rubrica e os critérios
     comuns, com confiança Baixa declarada;
   - dúvida sobre o que é uma aplicação.

   Antes de seguir, rode `app_map.py estimate . --app <nome> ...` com as aplicações escolhidas e
   cole a saída: tokens e custo estimados de cada parecer, sem cache. Sem dúvida e com até três
   aplicações, siga direto, com a estimativa à vista. Acima de três, confirme a lista e o custo
   antes: cada parecer lê muito código.

   Lista fechada, abra a execução: `app_map.py run start . --app <nome> --app <nome> ...`.

3. **Contexto.** Leia `CLAUDE.md`, `specs/`, `decisions/` e `brain/engineering/` do projeto.
   Carregue o repertório BKS (`references/repertorio-bks.md` da skill) e anote a versão dele, que
   vai no cabeçalho de cada parecer. Se `BKS_VAULT` estiver definido, calibre a persona pelo vault
   como a skill descreve; sem vault, siga com a persona base e registre isso em cada parecer.

4. **Parecer por aplicação**, pelo modo Análise da skill. Antes de ler o código, rode
   `app_map.py map . --app <nome>`: o mapa e as violações dele entram no parecer como medidos. O
   parecer vai em `outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.html`, com o backlog
   `fix-N` ao lado (`.backlog.md`), validado por
   `python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py check <arquivo> --repo .`. Nunca sobrescreva:
   nome repetido ganha `_HHmm`. Se houver parecer anterior da mesma aplicação nessa pasta, compare
   com ele.

   Gravado o parecer, marque a aplicação: `app_map.py run done . --app <nome> --report <caminho do
   html>`. É o que permite retomar com `--resume` se a sessão cair no meio.

5. **Fundamentação**, uma por projeto, pelo modo Fundamentação da skill, em
   `outputs/references/`. Gere versão nova só se algum conceito ou decisão entrou, mudou ou saiu.

6. **Lente pessoal, opcional.** O parecer mede contra um dev pleno; a skill `bks-daiwl` mede
   contra o que o próprio desenvolvedor domina. Se houver configuração dela (`.daiwl/config.md`
   no repositório, `~/.daiwl/config.md` ou `DAIWL_VAULT`), ofereça rodar o `analyze` dela em cada
   aplicação avaliada, seguindo `${CLAUDE_PLUGIN_ROOT}/skills/bks-daiwl/SKILL.md`. A saída fica no
   histórico da `bks-daiwl`, não em `outputs/`. Sem configuração, diga em uma linha que a lente
   pessoal não rodou por falta de configuração da `bks-daiwl`, sem oferecer `init`, e siga.

7. **Registro.** Grave o critério desta execução em
   `docs/prompts/prompt-maintainability-{YYYY-MM-DD}.md`: aplicações avaliadas e puladas, stack e
   tipo de cada uma, persona usada (com ou sem vault), versão do repertório BKS, commit de cada mapa
   (`outputs/maintainability/map/<app>.json`), estimativa de custo mostrada, perguntas feitas e
   respostas. É o que permite comparar duas execuções com a mesma régua. Se o passo 6 rodou, registre também a nota pessoal
   de cada aplicação.

8. **Reporte**, uma linha por aplicação: nome, nota, faixa, confiança, caminho do parecer e número
   de itens do backlog por prioridade, mais a nota pessoal da `bks-daiwl` quando o passo 6 rodou.
   Depois, uma linha com a versão da fundamentação, ou "fundamentação sem alterações; versão atual vN".

Nunca pontue sem evidência e nunca aplique critério de uma stack a outra. Na dúvida, pergunte.
