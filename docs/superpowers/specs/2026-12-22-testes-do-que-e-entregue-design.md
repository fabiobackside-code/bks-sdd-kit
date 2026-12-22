# Kit 1.6.0 — o teste cobre o que é entregue, e a régua é o quality gate do SonarQube

> 2026-12-22 · porte do `ADR-030` do harness `bkhar` 3.6.0 (`57cf6bf`), no recorte que o kit tem ·
> aprovado pelo Fabio em 22/12

## Intenção

O Fabio achou o ciclo de testes lento e caro. Os testes devem cobrir o que o projeto entrega (API,
serviço, worker, componente), rodar no SonarQube e buscar testabilidade, manutenibilidade e
ausência de falha de segurança. No harness, só 28% das linhas de teste de um projeto real testavam
a aplicação; o resto era laboratório, scanner de arquitetura, varredura de segredo, pin de pacote
e teste de comentário.

## O que muda no kit

1. **A `bks-tests` passa a testar o que é entregue.** A base é a versão 3.6.0 do harness.
   - Cada cenário de regra do `TEST-*.md` vira um teste unitário da peça.
   - Testcontainers fica só para adapter de banco ou de fila.
   - O payload de injeção contra banco real continua onde texto livre chega a SQL.
   - Sai a meta fixa de 90%, e o limiar `<Threshold>` sai do `.csproj`.
   - Saem as fases de relatório HTML, scripts de execução e CI próprio.
   - A cobertura é gerada em OpenCover, e o SonarQube entra no pipeline com
     `sonar.qualitygate.wait=true`.
   - As exclusões do SonarQube vão para o `begin` do SonarScanner, porque o SonarScanner for .NET
     não lê o `sonar-project.properties`.
2. **Regra de processo não vira teste.** O `CommentBudgetTests` sai da `bks-dotnet-solutions` e da
   `comment-convention.md`; a convenção fica com o hook `comment_budget` do kit.
3. **O `/bks:loop` fecha com a cobertura gerada.** No goal de testes verdes (G2), a porcentagem é do quality gate, no
   pipeline do pull request, não do loop.
4. **Uma guarda estrutural** recusa guia que fixe meta de cobertura, gere `tests/lab/` ou traga
   `class CommentBudgetTests`. Ela também exige o quality gate e o OpenCover no guia do SonarQube e
   recusa a instrução de gravar o `sonar-project.properties` numa solution .NET.

## Abordagens

1. **Copiar a `bks-tests` do harness e tirar o que o kit não tem** (escolhida): a do harness é a
   evolução da do kit, que ainda mandava criar a estrutura de testes "dentro do projeto único em
   `src/`" e tinha fases que saíram.
2. Editar a `bks-tests` antiga do kit no lugar: daria o mesmo resultado com mais diff e mais chance
   de divergir do harness.
3. Portar o harness inteiro, com o teste de camadas fixo: descartado nesta versão (ver abaixo).

## Decisões minhas (passíveis de troca)

- **O `LayerDependencyTests` não entra.** O kit não tem teste de arquitetura fixo em nenhuma
  stack. Trazer os três arquivos do harness (.NET, Go e TypeScript; 542 linhas) é acrescentar conteúdo, e
  fica como candidato à 1.7.0, porque traz a checagem de SQL só com parâmetro, que fecha uma lacuna
  de segurança do kit. Na 1.6.0, a regra de camada segue com a revisão e o hook `no_dispatcher`.
- **O que depende de peça que o kit não tem sai do texto portado:**
  - a classe de task (`produto`, `sensivel`, `ferramenta`) e o `recovery.py`;
  - o `secret_guard`, cujo papel passa ao SonarQube;
  - o `install_guards` e o `.bkhar/guards/`;
  - o histórico do `/bkhar:retro`;
  - os IDs `COD-` e `SEC-`.
- **Custo assumido:** no kit, o `comment_budget` é hook da sessão do Claude e não roda no CI do
  projeto. Sem o `CommentBudgetTests`, a edição humana fora da sessão não é barrada. O texto da
  convenção passa a dizer isso.
- **O `bks-sdd` não muda.** O `skills/bks-sdd/SKILL.md` está apagado no working tree, e o sistema
  nega abrir o arquivo com o conteúdo original, mas aceita escrever conteúdo curto no mesmo
  caminho. A linha que recomenda o `CommentBudgetTests` fica até o arquivo voltar.
- **No checklist da `bks-dotnet-solutions`, Testcontainers passa a valer só para adapter de banco
  ou de fila**, como no ADR; o harness ainda diz "adapters de saída".
- **Branch `feat/1.6.0` a partir da `main` (`ef8dea1`).**
- **O eval não roda**, como nas versões anteriores.

## Prova antes de fechar

Precisam fechar com 0 falhas:

- `python tests/test_structure.py`, com a guarda nova falhando antes da mudança;
- `python tests/test_context_intake.py`;
- `python tests/test_app_map.py`;
- `python tests/test_backlog.py`;
- `bash hooks/tests/run.sh`.
