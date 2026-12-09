---
description: Dispara o agente reviewer em invocação separada e read-only para revisão independente de segurança e conformidade.
---

Dispare o agente `reviewer` em invocação SEPARADA da sessão
de implementação — read-only, nunca quem escreveu o código revisando a si mesmo.

Argumento esperado: qual repo revisar (${BKS_VAULT}/repos/{categoria}/{projeto}). Se não informado, pergunte
antes de continuar — nunca adivinhe o projeto ativo.

Pré-requisitos:
1. O projeto tem manifesto em {repo}/.claude/multiagente.md? Se não, PARE e oriente a criar a
   partir do template `manifesto-projeto.md` antes de revisar código crítico.
   Precedência de template: `{repo}/.bks/templates/`, senao `${BKS_VAULT}/workbench/templates/`, senao `${CLAUDE_PLUGIN_ROOT}/templates/`.
2. Rode a rota da revisão, sem modelo, e cole a saída:

   ```
   python ${CLAUDE_PLUGIN_ROOT}/scripts/app_map.py route {repo} --git <base>..HEAD
   ```

   Ela segmenta cada arquivo do diff: domínio, porta, adapter de entrada, adapter de banco, SQL,
   arquivo de projeto, teste ou documentação. Diz se o segmento chama o `reviewer` e por quê, e
   estima os tokens e o custo da revisão antes de gastar.
3. A rota não substitui o manifesto. Confira você mesmo se a mudança toca alguma "Área sensível"
   declarada nele: se tocar, o `reviewer` roda mesmo que a rota não o chame. Se nem a rota nem o
   manifesto o chamam, a revisão é opcional — não gaste Opus revisando mudança de documentação.

Revisão de escrita — sempre que a mudança toca documentação viva (`README.md`, `ARCHITECTURE.md`,
cânone, spec, treinamento), mesmo sem área sensível e sem manifesto; a rota avisa com "revisão de
escrita". Roda nesta sessão, sem o agente `reviewer`:

1. `python ${CLAUDE_PLUGIN_ROOT}/hooks/scripts/writing_guard.py <arquivos .md tocados>` — cole a
   saída. Achado volta para correção.
2. Leia cada arquivo pela checklist e pela nota por dimensão da skill `bks-writing`. Reporte a
   nota de cada dimensão e o total; abaixo de 45, diga o que revisar.

Contexto obrigatório para o reviewer:
- `skills/bks-standards/references/checklist-revisao-critica.md`
- Seção "Invariantes do domínio" e "Áreas sensíveis" do manifesto do projeto
- {repo}/decisions/ (não repetir achado já decidido/aceito NESTE projeto)
- Diff ou arquivos específicos da entrega (não o repo inteiro), com o segmento de cada um e o
  motivo que a rota deu

Saída esperada: lista de achados no formato arquivo:linha/problema/exploração/severidade, ou
declaração explícita do escopo verificado se nada foi encontrado.

Achado crítico bloqueia a entrega e vira backlog de correção. Grave os bloqueantes em
`{repo}/outputs/review/backlog-<AAAA-MM-DD>.md`, um bloco `fix-N` por achado, no formato de
`${CLAUDE_PLUGIN_ROOT}/skills/bks-maintainability-review/references/backlog.md` (crítico é `P0`,
alto é `P1`). Valide e monte as ondas:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py check <backlog> --repo {repo}
python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py waves <backlog>
```

Cada item vira uma task de correção do `/bks:loop`, executada pelo `builder` em invocação
separada, onda por onda: dois itens da mesma onda nunca tocam o mesmo arquivo. O item que não
reproduz mais encerra como "não reproduz", com evidência, e conta como resolvido.
