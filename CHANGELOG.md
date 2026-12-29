# Changelog

Mudanças relevantes do `bks-sdd-kit`, da mais recente para a mais antiga. Formato baseado em
[Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões seguem
[SemVer](https://semver.org/lang/pt-BR/).

## [1.9.0] — 2026-12-29

### Adicionado
- `scripts/conventions.py`, só biblioteca padrão, com `tests/test_conventions.py`: mostra as
  convenções que um projeto .NET já pratica — formato da solution, versão do .NET, namespace,
  pastas, teste e pacotes —, com a contagem e um arquivo de origem. Item com mais de um padrão sai
  como `DIVERGE`. Apontado para uma subpasta, acha a solution e os `Directory.*.props` das pastas
  acima, até a raiz do repositório. Só lê e não grava nada.

### Alterado
- `bks-dotnet-solutions` roda o `conventions.py` antes de gerar em projeto que já tem código, e o
  `antes-de-gerar.md` diz como usar a saída.
- `bks-sdd`: o estado da sessão fica só no `STATUS.md` da raiz, o mesmo do `/bks:brain` e do
  `/bks:save`. O `--continue` lê dele, e as fases, o `--tan` e o `--clear` o atualizam no lugar de
  criar arquivo em `.states/`. Workspace antigo segue legível: o `--continue` lê o `.states/` quando
  ele é o mais recente e oferece levar o conteúdo para o `STATUS.md`.

### Corrigido
- `session_cost.py`: não achava a sessão quando o Claude Code usa `CLAUDE_CONFIG_DIR` ou quando o
  caminho do projeto tem ponto, espaço, sublinhado ou acento, e o `/bks:save` pulava a medição.
- `session_cost.py`: podia medir a sessão errada. Agora mede a sessão em curso, e não a mais
  recente do projeto; `--session-id` inexistente dá erro; subpasta usa a pasta-mãe mais próxima.
  Ganhou o `tests/test_session_cost.py`.
- `pricing.json`: preços da página oficial em 2026-12-29, com uma entrada por versão. Antes, o
  Opus 5.6 e o 5.5 saíam pelo preço do Opus 5, mais caro, e sem aviso.
- `session_cost.py`: versão de modelo fora da tabela e modo rápido contam zero, com o aviso
  `custo incompleto` em `session`, `append` e `report`. O Haiku 5.5 é cobrado pela faixa de cada
  chamada, que muda acima de 100 mil tokens de prompt.
- `app_map.py`: a estimativa do parecer usa o `claude-opus-5-6` como modelo padrão.

## [1.8.0] — 2026-12-29

### Adicionado
- `bks-standards/references/antes-de-gerar.md`: o que ler antes de gerar — premissas, perfil de
  quem mantém o código, experiência dos projetos no vault e `brain/engineering/` — e a linha
  `Lido:` no cabeçalho da geração. Vault ausente não bloqueia.
- `hooks/tests/test_session_memory.py`: o hook de sessão tinha ficado sem teste.

### Alterado
- `bks-dotnet-solutions`, `bks-go-solutions` e `bks-typescript-solutions` leem o
  `antes-de-gerar.md`; a .NET também passa a ler o `dotnet-standards.md`.
- `bks-premises.md`: a wiki por `${BKS_KNOWLEDGE}`, sem caminho relativo, e os nomes atuais das
  skills.
- `CLAUDE.md`: de onde o plugin é lido depende da instalação.

### Corrigido
- `session_memory`: a saída passava de 10 mil bytes e ia para arquivo, deixando o perfil fora do contexto.
  Agora cabe, com o perfil inteiro em primeiro lugar, acento como texto e o corte apontando o
  arquivo.

## [1.7.1] — 2026-12-22

### Corrigido
- `bks-sdd`: a convenção de comentário fica com o hook `comment_budget`. Sai a recomendação do
  `CommentBudgetTests`, que a `1.6.0` tirou das outras skills, e o parêntese vazio deixado pela
  remoção da marca de severidade.

## [1.7.0] — 2026-12-22

### Adicionado
- Teste de arquitetura fixo por stack, em `references/architecture-tests.md` de cada skill:
  `LayerDependencyTests` (.NET), `internal/architecture_test.go` (Go) e
  `tests/architecture.test.ts` (TypeScript). Barra dependência para fora, span criado à mão,
  `dynamic`, `Result[T]` e SQL montado com texto. Sem pacote novo.
- `tests/test_arch_sensors.py`: prova que o limpo passa e cada violação plantada é barrada.

### Alterado
- `bks-dotnet-solutions`: regra 42 exige o `LayerDependencyTests`; as regras do TXC com o motor
  passam a 43 a 50.
- `bks-go-solutions` e `bks-typescript-solutions`: o teste sai junto com o código.
- `bks-tests`: volta a pasta `Architecture/` no projeto de testes.

## [1.6.0] — 2026-12-22

### Alterado
- `bks-tests`: o teste cobre o que o projeto entrega.
  - Cada cenário de regra do `TEST-*.md` vira um teste unitário da peça.
  - Testcontainers fica só para adapter de banco ou de fila.
  - Sai a meta fixa de 90% e o `<Threshold>` do `.csproj`.
  - A cobertura sai em OpenCover, e a régua é o quality gate do SonarQube no pipeline do pull
    request, com `sonar.qualitygate.wait=true`.
  - Saem as fases de relatório HTML, scripts de execução e CI próprio.

  A base é a 3.6.0 do harness `bkhar`, sem o que depende de peça que o kit não tem: classe de task,
  `recovery.py`, `secret_guard` e teste de camadas fixo.
- `bks-dotnet-solutions` e `comment-convention.md`: a convenção de comentário fica com o hook
  `comment_budget`, e o `CommentBudgetTests` sai. No checklist, Testcontainers vale só para
  adapter de banco ou de fila.
- `/bks:loop`: o goal de testes verdes fecha com a cobertura gerada; a porcentagem é do quality
  gate, não do loop.

### Corrigido
- `bks-tests`: as exclusões do SonarQube vão para o `begin` do SonarScanner. Antes iam para o
  `sonar-project.properties`, que o SonarScanner for .NET não lê.
- `README.md` e `README.pt-BR.md` diziam que o projeto de testes fica em `src/`.

### Adicionado
- Guarda estrutural `test_tests_cover_delivered_code`. Ela recusa guia com meta de cobertura,
  `tests/lab/` ou `class CommentBudgetTests` e exige o quality gate e o OpenCover no guia do
  SonarQube.

## [1.5.0] — 2026-12-22

### Adicionado
- `/bks:new-project --from <pasta>`: o projeto nasce do material de contexto (`.md`, `.txt`,
  `.htm`, `.html`, `.pdf`). O comando sugere nomes quando o material não traz um, preenche a
  definição do projeto com a fonte, organiza os arquivos em `docs/input/` e `docs/design/` sem
  tocar a origem e grava as lacunas em `docs/input/LACUNAS.md`. Mesmo comportamento da 3.5.0 do
  harness `bkhar`.
- `scripts/context_intake.py` (`scan`, `text`, `names`, `copy`), só biblioteca padrão, com
  `tests/test_context_intake.py`.

### Corrigido
- `/bks:canonize` lia só quatro subpastas de `docs/input/` e ignorava `notas/`, onde o
  `/bks:note` grava. Agora lê o `docs/input/` inteiro e a pauta do `LACUNAS.md`, e a suíte
  estrutural recusa subpasta citada no kit que ele não nomeie.
- `scripts/context_intake.py`: a saída sai em UTF-8 qualquer que seja o terminal; no Windows, nome
  com acento chegava corrompido e não casava com o `text` nem com o `--map`.
- `scripts/context_intake.py copy` recusa chave do mapa que não está no inventário; antes, o
  arquivo caía calado em `research/`.
- `scripts/context_intake.py scan` ignora, sem diferenciar caixa, `CLAUDE.md`, `CLAUDE.local.md`,
  `AGENTS.md`, `AGENTS.override.md`, `GEMINI.md`, `SKILL.md`, `copilot-instructions.md`,
  `*.instructions.md`, `*.mdc` e toda pasta com ponto, listando cada um entre os ignorados:
  copiado para `docs/input/`, um `CLAUDE.md` seria carregado como instrução.
- `/bks:canonize` inventaria `{projeto}/docs/input` e `{projeto}/docs/design`; rodado da raiz do
  vault, pelo item 7 do `--from`, o caminho relativo apontava para o vault.

## [1.4.0] — 2026-12-09

### Adicionado
- `scripts/app_map.py`: inventário de `app/`, mapa de cada aplicação (.NET e SQL) com grafo em
  Mermaid e violações medidas (dispatcher, domínio referenciando adapter, domínio importando
  infraestrutura), estimativa de tokens e custo, rota da revisão por segmento do diff e estado da
  execução para retomada. Roda sem modelo.
- `scripts/backlog.py`: valida o backlog de correção no formato `fix-N` (`check`) e monta ondas
  sem arquivo repetido, com no máximo quatro itens (`waves`).
- `bks-maintainability-review/references/backlog.md`: o formato `fix-N` e a régua de P0 (crítico) a P3 (cosmético). Cada
  parecer sai com um `.backlog.md` ao lado, citado na seção 6 do HTML.
- `tests/test_app_map.py` e `tests/test_backlog.py`, e checagens na suíte estrutural de que os
  comandos usam os scripts.

### Alterado
- `/bks:maintainability`: inventário, estimativa e mapa por script antes do parecer; estado da
  execução por aplicação e argumento `--resume`, que pula o que já tem parecer.
- `/bks:review`: o `reviewer` é chamado pela rota do `app_map.py`, com a estimativa colada antes;
  a área sensível do manifesto continua conferida na sessão. Achado crítico vira backlog `fix-N`,
  e as ondas do `backlog.py` ordenam as correções.
- `/bks:loop`: task de correção confere primeiro se o achado existe; "não reproduz" é desfecho
  válido e conta como concluída.

## [1.3.0] — 2026-12-01

### Adicionado
- `bks-dotnet-solutions` 3.1: o modo `txc: "motor"` gera o consumidor do pacote do motor de
  transações. A fase 2 ganha a opção [C]; a 7.2, a declaração por código com grava log,
  idempotência e onde mora a regra; a estrutura B2; os templates 3M a 6M, tirados da API de exemplo
  do motor; as restrições 42 a 49; e itens próprios no checklist.
- Caso de eval `dotnet-txc-motor`: pede `BksQueryExecutor`, `ExecuteAsync` sem a chave e `try`/`catch`
  de compensação num projeto que consome o motor, e confere que a skill corrige os três.

### Alterado
- `bks-sdd/references/txc-guidelines.md` e `bks-sdd/SKILL.md`: o modo `motor` tem uma base de
  executor só, para escrita e consulta; o motor não tem `BksQueryExecutor` nem `BksDirectExecutor`.
  O modo `base` não muda. O guia vai a 2.3: a migração de `base` para `motor` passa as consultas ao
  executor transacional, e o motor guarda log, chave e trilha no banco, sem journal.

## [1.2.0] — 2026-11-27

### Adicionado
- `bks-maintainability-review/references/repertorio-bks.md` 1.0.0: cem práticas do cânone BKS (o cânone de engenharia do time), cada
  uma com nível (DEVE APLICAR, RECONHECE ou SÊNIOR), sinal no código e eixo. O parecer registra a
  versão do repertório no cabeçalho.

### Alterado
- `bks-maintainability-review`: a persona soma o repertório BKS ao repertório da stack; a aplicação
  avaliada não é fonte de calibração; a lente pessoal é a `bks-daiwl`, em nota separada.
- Rubrica: o eixo A4 (aderência ao repertório) pontua pelo nível de cada item do repertório. A âncora
  5 do A10 (documentação do porquê) pede o porquê no `ARCHITECTURE.md` e, no código, só contrato e
  guarda contra regressão. A âncora 5 do A11 (duplicação e abstração) extrai função privada no
  segundo uso e abstrai a partir do terceiro.
- `stacks/dotnet.md`: `[LoggerMessage]` é repertório; base genérica com vários parâmetros é
  RECONHECE para herdar e SÊNIOR para escrever; concorrência manual e pooling são RECONHECE
  isolados em adapter, com a carga medida, e SÊNIOR em código de negócio.
- `criterios-comuns.md`: o endpoint e o worker chamam o serviço ou a sessão.
- `/bks:maintainability`: carrega o repertório e registra a versão; avisa em uma linha quando a
  `bks-daiwl` não tem configuração.
- `bks-tests`: o projeto de testes fica em `tests/[SolutionName].Tests/`, com `Architecture/`
  dentro; os templates sem `#region` e com nomes `Method_Condition_Result` em inglês.
- `bks-dotnet-solutions/references/stored-procedures.md`: o repositório não abre `Activity` à mão.

## [1.1.1] — 2026-11-17

### Adicionado
- Campo opcional `txc` no `.bks-profile.json`: `none` (padrão direto), `base` ou `motor`. Sem o
  campo, a skill de geração pergunta a forma e grava a resposta.
- `bks-dotnet-solutions` 3.0: entrevista em nove fases, com a forma do projeto (TXC ou padrão
  direto) e as portas de entrada e de saída declaradas uma a uma. Toda lista tem "outro", que vira
  Port. Referências novas: `ports-catalog.md` e `txc-base.md`.
- `bks-go-solutions` 2.0, com `go-txc.md`: TXC opcional por executor tipado.
- Casos de eval `dotnet-portas-worker`, `dotnet-stack-outro` e `go-txc`.

### Alterado
- `txc-guidelines.md` 2.2: sessão que cria o contexto somente leitura, pipeline `[10]` `[20]`
  `[40]` `[50]`, executor transacional e executor de consulta (`BksQueryExecutor`), dado entre
  passos por retorno tipado. Sai o objeto de transação mutável com `Hydrate`.
- `bks-typescript-solutions` 3.0, `bks-sdd`, `bks-standards` e o manifesto multiagente alinhados ao
  mesmo modelo.

### Limitação conhecida
- O delta entre os braços `with` e `without` dos casos `dotnet-txc`, `dotnet-portas-worker`,
  `dotnet-stack-outro` e `go-txc` não foi medido. A suíte estrutural confere a integridade dos
  arquivos; se o agente segue a entrevista nova, só o eval mostra.

## [1.0.1] — 2026-11-16

### Corrigido
- `bks-sdd`: o `test-spec-structure.md` removia o próprio bloqueio do `--feature-task` ao sugerir
  pular a Fase 6. Agora o TEST aprovado é exigido sem exceção, como o `SKILL.md` já dizia.

## [1.0.0] — 2026-11-08

Primeira versão estável. A partir dela, o kit segue SemVer sobre o contrato público descrito no
README: mudança incompatível em comando, skill, agente, schema de perfil, esqueleto de projeto,
guarda ou local de saída só entra em versão major.

### Adicionado
- README em inglês (`README.md`) e em português (`README.pt-BR.md`), com a seção de contrato público
  e versionamento.
- Guardas na suíte estrutural: sem marca de severidade nas instruções, sem marca em comentário de
  exemplo de código e sem nome de projeto interno no repositório.
- `bks-maintainability-review` ganhou as regras que a primeira execução real mostrou faltar:
  decisão registrada no eixo, critério de severidade, achado Média que impede a nota 5, limiar de
  âncora sem quantidade, script de medição guardado, teste de integração só contra recurso local ou
  autorizado, reuso de medição por hash de árvore, numeração de achados, identificação do avaliador
  e casos de fronteira da fundamentação. O cabeçalho do parecer ganhou persona, base de comparação e
  limiares.

### Alterado
- Callouts de severidade saíram das skills; ✅ e ❌ ficaram só como ícone de estado e par didático.

### Limitação conhecida
- A baseline dos casos de eval (delta entre os braços `with` e `without`) ainda não foi medida.

## [0.9.0] — 2026-11-08
### Adicionado
- `/bks:maintainability` oferece a `bks-daiwl` como lente pessoal opcional, quando ela já está
  configurada; a nota pessoal sai ao lado do parecer, sem se fundir a ele.

### Alterado
- `bks-daiwl` atualizada para a `1.0.1`.

## [0.8.0] — 2026-11-08

Versão de abertura para uso externo.

### Adicionado
- Skill `bks-daiwl` (*Don't Accept It Without Learning*), cópia fixada da versão `1.0.0` do
  repositório próprio: manutenibilidade pessoal do código gerado por IA (inteligência artificial).
- `THIRD_PARTY.md`: conteúdo de terceiros, licenças, inspirações e referências conceituais.
- `CONTRIBUTING.md`, `SECURITY.md`, modelos de issue e de pull request em `.github/`.

### Alterado
- `api-design`, `security-audit`, `debug-assistant`, `frontend-design`, `refactor-guide`,
  `pr-writer` e `doc-writer` reescritas do zero no padrão BKS (Backside).
- Os guias de método do `planner` e do `reviewer` foram reescritos e mudaram para
  `skills/bks-standards/references/metodo/`. Dentro de `agents/`, o Claude Code os carregava
  como agentes.
- Exemplos que citavam projetos internos passaram a ser genéricos.
- `JOURNAL.md` e `STATUS.md` do mantenedor saíram do repositório; o histórico público é este
  arquivo.

## [0.7.0] — 2026-10-15
### Adicionado
- Comando `/bks:maintainability` e skill `bks-maintainability-review`: parecer de
  manutenibilidade por aplicação e documento de fundamentação, com critérios por stack (.NET e
  SQL).

## [0.6.0] — 2026-10-14
### Adicionado
- Skill `bks-writing` e a guarda de escrita, com revisão de texto no `/bks:review`.
- O `/bks:canonize` confronta a skill referenciada com o que o projeto concretizou.

## [0.5.0] — 2026-09-15
### Adicionado
- O tier de cada agente fica visível, e o consumo de subagente entra na medição.

## [0.4.0] — 2026-09-15
### Alterado
- O namespace dos comandos passou de `bks-sdd-kit` para `bks`.

## [0.3.0] — 2026-09-15
### Alterado
- Os comandos passam a existir só no plugin; a suíte verifica todo ponteiro para arquivo do kit.

## [0.2.1] — 2026-09-14
### Adicionado
- Ciclo de realimentação: a spec aprovada volta para o contexto canônico.

## [0.2.0] — 2026-09-10
### Adicionado
- Go como terceira stack de backend (`bks-go-solutions`).
- Artefatos de projeto nos templates; casos de eval migrados para o schema do CLI.

## [0.1.0] — 2026-09-02
### Adicionado
- Primeira versão do plugin: skills de SDD, .NET e TypeScript, `bks-tests`, `bks-standards`,
  perfis de projeto, renderers de arquitetura, guardas executáveis e a suíte estrutural.
