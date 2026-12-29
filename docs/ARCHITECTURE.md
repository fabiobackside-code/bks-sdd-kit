# Arquitetura do bks-sdd-kit

## O que este repositório é

Um plugin do Claude Code. Não contém código de aplicação — contém **processo**: instruções que o
agente carrega para conduzir um ciclo de Spec-Driven Development.

A unidade de entrega é o pacote instalável. Antes deste repo, skills, comandos e agentes viviam
soltos em pastas de usuário, sem versão e duplicados entre a instalação global e o vault. O
empacotamento existe para dar a essas peças uma única fonte da verdade, versionada.

## Estrutura

```
.claude-plugin/     manifestos (plugin.json, marketplace.json)
skills/             skills, cada uma com SKILL.md + references/
commands/           slash commands
agents/             subagentes com papel e modelo declarados
scripts/            utilitários sem modelo chamados pelos comandos: custo, mapa da aplicação, backlog
hooks/              guardas executáveis de regra
evals/              suites de eval das skills, um diretório por caso
docs/               está documentação
```

## Decisões

### Progressive disclosure nas skills

Cada skill tem um `SKILL.md` de entrada e um diretório `references/` carregado sob demanda. O
`SKILL.md` decide qual referência abrir; o conteúdo pesado não entra no contexto até ser
necessário.

O motivo e custo: uma skill que carrega todas as suas fases a cada invocação paga por instrução
que não vai usar. `bks-sdd` tem sete fases; um comando de status não precisa das outras seis.

`bks-tests` nasceu já neste formato: era um slash command de 2043 linhas que entrava inteiro no
contexto a cada invocação. Virou um `SKILL.md` de 93 linhas — regras inegociaveis, tabela de fases
e ponteiros — com sete referências abertas sob demanda.

Estado atual: `bks-sdd`, `bks-dotnet-solutions` e `bks-typescript-solutions` tem `references/`,
mas o `SKILL.md` ainda concentra as fases. O adelgacamento está planejado para depois das suites
de eval — refactor de skill validada em uso sem rede de teste e aposta, não engenharia.

`bks-go-solutions` nasceu no formato alvo: 222 linhas de entrada — registro de tipos, variáveis,
fluxo, base de aprendizado e checklist — contra 856 do .NET e 716 do TypeScript, com os cinco
prompts especializados em `references/`, abertos um por vez. É a referência de como as outras três
devem ficar.

### O delta de linguagem mora em `bks-standards`, não na skill geradora

As premissas (TXC, pipeline explícito, Result, calisthenics, pragmatismo token-aware) são método,
não linguagem, e vivem em `bks-standards/references/bks-premises.md`. As skills geradoras
produzem estrutura e apontam para lá.

Go forçou a distinção a ficar explícita, porque é a primeira linguagem do kit que **contradiz** o
padrão-base em pontos concretos: `error` idiomático no lugar de `Result[T]`, imutabilidade por
disciplina sem `record`, interface declarada no consumidor e não no provedor, wiring manual sem
container, e metade do Object Calisthenics chegando por early return em vez de polimorfismo.

Esse delta ficou em `bks-standards/references/go-standards.md`, simétrico ao `dotnet-standards.md`
que já existia — não dentro de `bks-go-solutions`. A alternativa (skill autossuficiente) duplicaria
premissa em duas casas, e premissa duplicada diverge na primeira mudança. `bks-premises.md` ganhou
um aviso no ponto onde o padrão-base é descrito em termos de C#, porque quem lê aquele parágrafo e
gera Go direto produz código que compila e que nenhum programador Go mantém.

### A skill de Go alimenta e consome uma base de aprendizado

`bks-go-solutions` é a primeira skill do kit que **escreve fora do projeto**: a cada geração,
consulta `${BKS_KNOWLEDGE}/wiki/go/` antes e registra depois. As demais só leem referência
estática.

A razão é que Go entrou como stack nova, sem os anos de prática que .NET e TypeScript já têm. O que
se aprende nos primeiros projetos é justamente o que não está em nenhuma referência — e sem
registro, se perde entre uma sessão e outra.

O registro é em duas casas, com papéis distintos, e é o que resolve a confidencialidade: o caso
completo com nomes reais fica em `brain/engineering/` do projeto (repositório fechado, contexto
ligado ao código); a wiki recebe a lição destilada e **anonimizada**. Os projetos de origem são de
domínio bancário — a lição é transversal, o caso não é. A regra de anonimização está no `index.md`
da base e repetida na skill, porque regra que vive num lugar só não sobrevive à pressa.

Quatro classes: padrão, armadilha, trecho e decisão Go vs .NET. A quarta existe para que a escolha
de stack seja revisitável com evidência, e não por impressão.

O risco conhecido é a base encher de trivialidade — página que repete o Effective Go. A contenção
é instrução explícita de só registrar o que custou tempo, e `status: draft` até a lição se repetir
em outro projeto. Se não bastar, o passo seguinte é uma guarda executável, não mais texto.

### Caminhos por variavel de ambiente

Os comandos de workbench referenciavam caminhos absolutos de uma maquina. Num pacote público isso
não funciona e vaza estrutura pessoal.

As referências passaram a `${BKS_VAULT}` e `${BKS_KNOWLEDGE}`. São duas, não mais: cada projeto
guarda sua própria memória, decisão e domínio, e não há hub central a apontar.

As skills não dependem de nenhuma das duas — operam sobre o diretório de trabalho atual, e por
isso servem a qualquer projeto sem configuração. Só dois comandos precisam do vault: `/bks:brain` no
modo panorama, que percorre `repos/`, e `/bks:new-project`, que cria dentro dele.

### Separação de papéis entre agentes

Quatro agentes com ferramentas e modelos distintos, não um agente genérico:

- `reviewer` e read-only e roda em invocação separada. Quem escreveu o código não revisa a própria
  segurança — o vies de quem implementou e saber que o filtro está la porque o pos nos outros
  três.
- `scribe` roda em Haiku e só registra o que foi confirmado com evidência. Documentação que
  infere resultado e pior que documentação ausente.
- `planner` não tem Bash nem Edit de código de produção. Separar quem específica de quem
  implementa evita spec escrita para caber no que já foi codado.
- `builder` opera sob LOOP-4 — no máximo quatro tentativas contra goals verificáveis (build
  limpo, testes verdes, cenários da `TEST` cobertos).

### Regra precisa de guarda executável

Regra que vive só em texto de instrução não sobrevive a pressa. Um SDK deste kit foi construido
inteiro — quatro fases, vinte e uma tasks — sem `README.md` nem `ARCHITECTURE.md`, e com quase um
terco do código em comentario. A regra existia havia uma semana. Vivia no lugar errado: era lida
na abertura da sessão, e não no ponto onde o trabalho e conferido.

Os guardas em `hooks/` são a resposta. Três deles recusam a escrita, não avisam:

- `no_dispatcher` recusa `MediatR` e equivalentes em `.cs`. Dispatcher esconde a ordem dos passos
  atras de uma convenção de tipo; não da para ler o fluxo sem procurar o handler.
- `comment_budget` recusa bloco acima de cinco linhas e marca de severidade. O que denúncia ensaio
  não e a proporção de comentario no arquivo, e o bloco longo — decisão e trade-off pertencem a
  este documento.
- `dod_docs` recusa a declaração de tipo público enquanto `README.md` e `ARCHITECTURE.md` não
  tiverem sido tocados na mesma leva. Le o working tree do git, não o conteúdo dos documentos:
  o guarda cobra que a documentação entre na mesma passada, não julga se ela ficou boa.

Três escolhas os mantém usaveis. Ignoram arquivo de teste, arquivo fora de repositório git e o
que não e `.cs`. Falha interna libera a escrita — guarda que quebra o fluxo por bug próprio e
desligado em uma semana, e a regra volta a ser intenção. E cada um tem teste em `hooks/tests/`,
pela mesma razão que existe: guarda sem teste também e só intenção.

### Schema dos casos de eval

Os casos vivem em `evals/<caso>/case.yaml` e o `plugin.json` os declara em
`experimental.evals`. O schema é do `claude plugin eval`, não nosso: fora dele o caso não carrega
e não roda.

O schema `1.1` difere do `1.0` em quatro pontos: `prompt` e `max_turns` vivem dentro de
`execution`; todo grader tem `name`; `with_only` não existe mais — `tool_used: Skill` já é tratado
como indicador de disparo, fora da pontuação; e `runs` fica no topo.

Os 18 casos passaram semanas escritos em `1.0` sem carregar. `test_evals` checava se o YAML
parseava e se o `name` batia com o diretório — nada disso falha quando o schema muda. A suíte
passava verde enquanto a suíte de eval estava inteira fora do ar.

Por isso `test_evals` valida contra o schema, e não contra o parser. A regra que só o CLI conhece
precisa de guarda deste lado; senão a próxima mudança de schema volta a passar despercebida até
alguém gastar crédito para descobrir.

Os nomes dos graders são derivados do critério — `sem-mediatr`, `verifica-propriedade` — e não
posicionais. O relatório do CLI os imprime a cada run, e `g1 falhou` não diz o que quebrou.

### O canônico é realimentado pela spec, e a divergência é detectada no `/bks:save`

O fluxo documental do kit foi desenhado em mão única: `/bks:canonize` consolida `docs/input/` e
`docs/design/` em `docs/canonical/CONTEXT.md`, o `/bks:prd` transforma isso em requisito e o `/bks:spec`
em FEAT e TEST. Na prática o sentido se inverte depois da primeira entrega: a FEAT aprovada e o
ADR fechado passam a ser a verdade do projeto, e o canônico envelhece sem que nada sinalize.

A correção tem duas metades, e cada uma resolve um problema diferente.

O `/bks:canonize` passou a ler `specs/` e `decisions/` como fonte, ao lado de `docs/input/` e
`docs/design/`. Sem isso, reconsolidar não recupera o que foi aprovado — o comando releria o
mesmo material de pesquisa e produziria a mesma versão. A alternativa considerada era uma nota
ponte em `docs/input/notas/`, escrita por quem fechasse a sessão: foi descartada porque a nota é
síntese de segunda mão, e o comando proíbe promover ao canônico o que não tem fonte. Spec
aprovada já é fonte, com caminho e data — não precisa de intermediário.

O `/bks:save` detecta a divergência por data de modificação: arquivo em `specs/` ou `decisions/` mais
recente que o `CONTEXT.md` significa canônico defasado. O alerta vai para a seção do que trava no
`STATUS.md`, não só para o relatório da sessão, porque é o `STATUS.md` que o `/bks:brain` lê na sessão
seguinte — aviso que morre no fim da sessão não é aviso, é ruído.

O `/bks:save` não roda `/bks:canonize` sozinho, e esse limite é deliberado. O `/bks:canonize` pergunta quando
encontra ambiguidade, e travar o fechamento de sessão numa pergunta de consolidação troca um
débito visível por uma sessão que não fecha. Projeto sem `docs/canonical/CONTEXT.md` não recebe
alerta nenhum: nem todo projeto usa o fluxo canônico, e alertar sobre ausência de um arquivo
opcional treina o leitor a ignorar o aviso.

A revisão foi considerada como lugar da detecção e descartada. O `/bks:review` dispensa mudança que
não toca área sensível — documentação, justamente — e o agente `reviewer` é read-only, em
invocação separada, sem o estado da sessão que aprovou a FEAT. Divergência de canônico também não
é achado de segurança em `arquivo:linha`, e diluir o contrato do agente enfraquece o que ele já
faz bem.

A detecção por `mtime` é grosseira de propósito — acusa divergência quando a spec mudou só de
formatação. O falso positivo custa uma reconsolidação; o falso negativo custa um canônico errado
alimentando o próximo `/bks:prd`.

### O projeto concreto realimenta a skill que ele referencia

Skill de componente — conceitos, guardas, fundamentos, guidelines — é escrita antes do código que
ela descreve. Enquanto o componente está em construção, o código decide coisas que a skill não
previa, e a skill envelhece em silêncio: quem a carrega numa sessão seguinte aplica a regra velha
com a autoridade de uma regra vigente.

O `/bks:canonize` confronta a skill referenciada pelo projeto com o que o projeto concretizou, e
classifica cada divergência. **Aprendizado** é a skill desatualizada: o canônico segue o projeto e
a entrada diz o que muda na skill. **Exceção** é o projeto divergindo de propósito, com a skill
valendo para os outros — e só é exceção com ADR que a registre. Sem ADR, a divergência é pergunta:
chamar de exceção o que ninguém decidiu é o mesmo que deixar a regra cair.

O comando reporta e não edita a skill. A skill mora fora do repositório do projeto — no plugin ou
em `~/.claude/skills/` —, e o `/bks:canonize` escreve só no repositório onde roda. A atualização é
de quem mantém a skill, com a entrada do canônico como fonte.

### Os comandos existem só no plugin

`/bks:brain`, `/bks:save` e os outros nove viviam em duas cópias: `commands/` deste repositório e
`~/.claude/commands/`, instalada à mão. A cópia global venceu a do plugin na resolução de nome, o
que tornava o repositório origem de um comando que não era o executado.

O custo apareceu quando a validação do `/bks:save` 0.2.1 rodou contra a cópia errada: o comando
exercitado não tinha a verificação do canônico que a sessão pretendia testar, e a prova registrada
no `JOURNAL.md` não valia.

As cópias divergiram em três eixos. Sete dos onze comandos diferiam só por acentuação. Quatro
divergiam em conteúdo, e nenhum dos dois lados era completo: o `save` do kit tinha o ciclo do
canônico, o global tinha a medição de consumo. O kit carregava dois ponteiros quebrados que a
cópia global não tinha.

A instalação global foi removida em 2026-09-15, depois de migrado o que ela tinha de melhor. Um
comando do método passa a existir só onde o plugin está instalado. A alternativa — manter as duas
com um script de sincronização — foi descartada: sincronizador é peça que alguém tem que lembrar
de rodar, e a duplicação já tinha produzido defeito exatamente por ninguém lembrar.

A medição de consumo saiu do corpo do `/bks:save` para `commands/references/medicao-consumo.md`, e o
`session_cost.py` resolve o `pricing.json` ao lado de si — validado rodando da cópia instalada
depois de apagada a global.

### Ponteiro para arquivo é verificado

O `test_structure.py` casava referências com `[a-z0-9-]+\.md`, que não alcança nome acentuado.
`checklist-revisão-crítica.md` citado contra `checklist-revisao-critica.md` em disco passava sem
ser visto — o mesmo defeito que `607d5e1` já corrigira uma vez em `documentacao.md`.

A suíte passou a verificar todo caminho entre crases que aponte para dentro do kit. Caminho do
projeto consumidor (`docs/canonical/`, `decisions/`) e molde com placeholder ficam de fora: não
existem neste repositório por definição. Seis ponteiros quebrados apareceram na primeira execução,
incluindo uma das três falhas que a suíte já acusava sem diagnóstico.

### O plugin chama-se `bks`, e o prefixo é assumido

Comando vindo de plugin é sempre namespaceado: a documentação do Claude Code diz que o prefixo
existe para evitar colisão entre plugins e que nenhuma chave de frontmatter o remove. `name:` no
arquivo do comando controla o sufixo, não o prefixo.

Descobriu-se isso depois de apagar a instalação global, quando os comandos passaram a responder
como `bks-sdd-kit:save`. A mesma documentação explica por que a cópia global vencia antes: a
precedência é enterprise > personal > project > plugin, e `~/.claude/commands/` é personal.

Três saídas foram pesadas. Reescrever a documentação para `bks-sdd-kit:` mantinha um prefixo de
dezessete caracteres. Restaurar a cópia pessoal devolvia `/save` puro e com ele a duplicação que
esta sessão eliminou. A escolhida foi encurtar o namespace: o plugin passou a chamar-se `bks`, e
os comandos respondem como `/bks:save`.

O `name` do marketplace continua `bks-sdd-kit`, assim como o repositório — só o nome do plugin
mudou, porque é dele que sai o prefixo. A instalação passa a ser `bks@bks-sdd-kit`.

### O tier do modelo e visivel, e o subagente entra na conta

Os quatro agentes ja escolhiam modelo por perfil no frontmatter, mas a escolha era invisivel em
execucao: so quem abrisse o arquivo sabia que o `reviewer` custa Opus. O tier passou a ser
anunciado na primeira linha de cada agente.

A medicao tinha um buraco maior. O `session_cost.py` le o bloco `usage` do transcript, e o
consumo de subagente nao esta la — o transcript do subagente e outro arquivo, sem `usage`. Numa
sessao desta data, tres subagentes consumiram 278.890 tokens que nao entravam em relatorio nenhum.

O dado existe na notificacao de conclusao (`<subagent_tokens>`), e o tipo do agente na chamada da
tool `Agent`; os dois se ligam pelo `tool-use-id`. O script passou a correlacionar os dois e
reportar uso por agente.

O que essa tabela **nao** faz e somar ao custo. A notificacao traz tokens, nao tier — o modelo
exibido e o que o agente declara. Multiplicar token por preco de um tier inferido produziria um
numero com aparencia de medida e fundamento de suposicao.

O script mede a sessão em curso, pelo id que o Claude Code põe no ambiente. Antes valia o
transcript mais recente do projeto, que com duas sessões abertas podia ser o da outra. Pelo mesmo
motivo, um `--session-id` que não existe dá erro: um custo atribuído à sessão errada entra no
ledger sem ninguém notar, e a medição pulada aparece.

O preço segue a mesma regra. O script aproximava pelo começo do nome, e o Opus 5.6 saía pelo preço
do Opus 5. Agora cada versão tem a sua entrada no `pricing.json`; a que falta conta zero, e o
relatório avisa que o custo está incompleto. O preço é aplicado quando a sessão é gravada, então o
ledger antigo guarda os valores da tabela da época.

### Como comparar um tier contra outro

O `planner` subiu para Opus em 2026-09-15, para medicao. A pergunta que isso abre — Opus paga o
proprio preco na especificacao? — nao se responde lendo duas specs e escolhendo a que soa melhor.
Isso e julgamento, nao medida, e e o mesmo vicio do eval sem delta.

A spec nao e o produto; o produto e a implementacao que ela permitiu. Tres sinais ja existem no
fluxo e sao contaveis:

| Sinal | Onde | O que denuncia |
|---|---|---|
| Tentativas do LOOP-4 | o `/bks:loop` registra | spec ambigua faz o builder errar e repetir |
| Achados do `reviewer` | `/bks:review` produz | spec que nao fechou invariante vira achado |
| FEAT alterada apos aprovada | git | spec que nao aguentou o contato com o codigo |

Compara-se um periodo, nao uma spec: dez FEATs num tier contra dez no outro. O custo aparece no
ledger; o beneficio, nas tres colunas acima. Se o tier mais caro poupa uma rodada de LOOP-4 por
spec, pagou — implementar errado e refazer custa mais que especificar bem.

Isso e indicio, nao experimento: projeto, dominio e complexidade mudam no meio. Serve para
decidir uma linha de frontmatter, nao para publicar conclusao.

### A escrita da documentação tem skill e guarda próprias

A documentação viva dos projetos tropeçava no número do ADR no meio da frase: o leitor tinha de
abrir a decisão para entender o parágrafo. A skill `bks-writing` fixa a regra central, que é
sintetizar a decisão no próprio texto. Quando a decisão ajuda, ela entra numa nota de fim de
parágrafo, com o número só no fim, como rastreio. A skill nasceu do padrão aplicado num projeto
consumidor, sobre quatro documentos de arquitetura e os decks de treinamento, e chegou aqui sem
nome, caminho ou exemplo daquele projeto.

Duas skills públicas sob licença MIT deram insumo: `writing-anti-ai` e `human-writing`. O texto
original de cada uma está em `skills/bks-writing/third-party/`, com a licença e o commit de origem,
e não é instalado como skill. Instaladas, as duas disputariam o gatilho com a `bks-writing` e
aplicariam regras que conflitam com o português técnico, como proibir o travessão. Por isso o
`references/fontes-externas.md` classifica cada regra delas: vale, foi adaptada ou foi descartada.
A suíte estrutural não verifica ponteiro dentro de `third-party/`, que é texto de terceiro sem
edição.

A guarda `writing_guard.py` roda depois da escrita, e não antes, ao contrário das guardas de
código. Frase longa e sigla sem definição têm falso positivo, e um bloqueio antes da escrita
travaria a edição de documento legado. Depois da escrita, o hook devolve ao agente os achados do
trecho escrito e não do arquivo inteiro, e mostra ao usuário o lembrete de rodar o `/bks:review`.
O `/bks:review` passou a conferir a escrita sempre que a mudança toca documentação viva, sem o
agente `reviewer`: roda a guarda nos arquivos tocados e dá a nota por dimensão da skill.

O mesmo script roda como linha de comando sobre o arquivo inteiro, e é assim que entra na DoD. A
contagem bate com a da guarda em PowerShell do projeto de origem: 75 achados no documento antes da
reescrita e nenhum depois, com a lista de siglas do projeto em `.bks/siglas-conhecidas.txt`.

Junto com a skill, o comentário de código perdeu o ponteiro para documento. A guarda contra
regressão diz o que quebra se alguém mudar a linha; o `ARCHITECTURE.md` diz na abertura para que
serve, e o comentário não precisa apontar para ele. O `doc-writer`, o `bks-dotnet-solutions`, o
`bks-sdd` e a mensagem do `comment_budget` seguem essa regra.

### A manutenibilidade é um comando próprio, separado do `/bks:review`

O `/bks:maintainability` avalia cada aplicação de `app/` e gera o documento de fundamentação do
projeto, pela skill `bks-maintainability-review`. Ele não entrou no `/bks:review` por três
diferenças. O agente `reviewer` só lê, e o parecer grava HTML. A revisão olha o diff de uma entrega
que toca área sensível, e a manutenibilidade olha o `app/` inteiro. Achado crítico da revisão
bloqueia a entrega, e a nota de manutenibilidade orienta a evolução sem bloquear nada.

A saída fica em `outputs/maintainability/` e `outputs/references/`, na raiz do projeto. A skill de
origem gravava ao lado do `.sln`, o que no kit poria relatório dentro de `app/`, no meio do código.

A persona é um desenvolvedor pleno. Quando `BKS_VAULT` está definido, o comando lê o perfil e a
wiki do vault para calibrar o repertório e citar as referências do time. Isso é a única leitura de
vault fora dos comandos de workbench, e é opcional: sem vault, o comando roda com a persona do kit
e diz isso no parecer. A regra de autossuficiência continua valendo, porque o vault melhora o
resultado sem ser condição para ele.

O núcleo da skill não conhece linguagem. Detecção, repertório e critérios de cada stack moram em
`skills/bks-maintainability-review/stacks/`, hoje com .NET e SQL. Java, Node, Go, PHP e Python
entram como arquivo novo, com as mesmas três seções, que a suíte estrutural exige. Aplicação de
stack sem arquivo não é pontuada em silêncio: o comando pergunta se pula ou se avalia só com a
rubrica, com confiança baixa. Cofre de credenciais e OpenShift saíram do núcleo para
`references/criterios-condicionais.md`, que só se aplica quando o código mostra a tecnologia.

O `/bks:canonize` sugere o comando no fim quando `app/` tem código. Antes disso, não há aplicação
para avaliar, e a sugestão seria ruído.

O que se mede sem modelo vem de script. Inventário, mapa, estimativa e retomada saem do
`scripts/app_map.py`, e o parecer começa do mapa medido, não de uma leitura livre do código.
O comando grava o estado da execução em `outputs/maintainability/run.json`, aplicação por
aplicação, e o `--resume` continua de onde parou. Uma sessão que cai no quarto de seis pareceres
não paga de novo os três primeiros.

### A `bks-daiwl` tem repositório próprio, e o kit carrega uma cópia fixada

A `bks-daiwl` evoluiu do `/bks:maintainability`, mas mede outra coisa. O `/bks:maintainability`
compara o código com uma régua fixa, a de um desenvolvedor pleno, com critérios por stack. A
`bks-daiwl` compara o código com o que o próprio desenvolvedor domina, a partir do vault, dos
repositórios e dos papers dele, e ensina a diferença. As duas compartilham a nota de 0 a 100, o
catálogo de fundamentos com fonte primária e o relatório em HTML.

As réguas não se fundem. O `/bks:maintainability` oferece a `bks-daiwl` como passo opcional, só
quando ela já está configurada, e a nota pessoal sai no histórico dela, ao lado do parecer. Fundir
as duas notas numa só misturaria duas perguntas: se o código é manutenível e se este desenvolvedor
o mantém.

Ela serve fora do kit — em Copilot, em Cursor, em Claude Code sem o plugin —, então a fonte da
verdade é o repositório `bks-daiwl`. O kit carrega uma cópia fixada numa versão, registrada no
`THIRD_PARTY.md`. A referência sem cópia faria o kit depender de instalação à parte, e o submodule
quebraria a instalação pelo marketplace.

### Conteúdo de terceiros só entra com licença, e inspiração não vira cópia

Sete skills de apoio e os guias de método dos agentes chegaram à `0.1.0` copiados de um produto
comercial sem licença de redistribuição. Na `0.8.0` elas foram reescritas do zero, sem consulta ao
original, e os guias saíram de `agents/references/`, onde o Claude Code os carregava como agentes,
para `skills/bks-standards/references/metodo/`. O histórico do repositório foi reescrito para
remover o material. A regra que fica: terceiro entra só em pasta `third-party/`, com `LICENSE` e
linha no `THIRD_PARTY.md`.

### A `1.0.0` congela um contrato público, não o texto das skills

O que a versão protege está no README: nomes de comandos, skills e agentes, o schema de perfil, o
esqueleto de projeto, as guardas e os locais de saída. Mudança incompatível nisso só entra em
versão major. A redação das skills, os critérios de rubrica e os casos de eval ficam fora do
contrato. Congelar o texto travaria a correção que o uso real pede, como a desta versão.

### Marca de severidade: o que a guarda recusa e o que ela deixa

A guarda recusa os callouts 🔴 ⚠️ 🟡 📌 nas instruções e qualquer marca dentro de comentário de
exemplo de código, porque a skill que mostra comentário com marca ensina o agente a escrevê-lo. O
✅ e o ❌ continuam como ícone de estado (fase ativa, spec aprovada) e como par didático de certo e
errado: ali eles descrevem, não argumentam. As linhas que enunciam a própria regra são isentas.

### O TXC é opcional por projeto, e o perfil diz qual forma o código toma

O TXC (Transaction Context, o contexto somente leitura de cada execução) vale para o projeto
inteiro ou para nada dele. O campo `txc` do `.bks-profile.json` decide: `"base"` gera sessão,
pipeline e executores dentro do projeto; `"none"` gera o padrão direto, em que a entrada chama um
serviço e o serviço chama a porta de saída. As skills de .NET, TypeScript e Go leem o campo antes
de gerar. As duas formas devolvem `PipelineResult<T>`, e por isso migrar do direto para o TXC não
troca assinatura.

Com o campo ausente, a skill pergunta a forma e grava a resposta no perfil. Todo projeto criado
antes da `1.1.1` gerava TXC sem declarar, e assumir o padrão direto mudaria o código desses
projetos sem aviso.

O modelo do TXC vem de um motor de transações em produção. O dado entre passos é retorno tipado,
e nenhum objeto muda ao longo do pipeline. O texto das skills tem origem no harness, que evolui o
método em repositório próprio e não escreve neste. Cada transporte é manual: entram os commits do
TXC, e o processo do harness, como o portão de arquitetura e a equipe de agentes, fica de fora.

### A régua do parecer é escrita onde o avaliador decidiria sozinho

A primeira execução real do `/bks:maintainability` teve três avaliadores em paralelo, e eles
tomaram umas vinte decisões que a skill não fixava, divergindo entre si na mesma decisão
registrada. Cada uma virou regra em `references/rubrica.md`, no `SKILL.md` ou em
`references/fundamentacao.md`. Nota que depende de quem avalia não compara versões.

### O pleno é medido contra o cânone do time, e o código avaliado nunca é fonte

A régua do parecer é um desenvolvedor pleno formado no cânone BKS (o cânone de engenharia do time),
não um pleno genérico. O
`references/repertorio-bks.md` lista as práticas que esse pleno aplica, reconhece ou deixa para o
sênior, cada uma com o sinal no código e o eixo que alimenta. Os itens vieram da wiki, das skills
do kit e das decisões dos projetos do time, e foram aprovados um a um pelo mantenedor.

O repertório tem versão própria, registrada em cada parecer, porque trocar um nível muda a nota.
A aplicação avaliada fica fora das fontes: um item que só existisse nela mediria o código contra
ele mesmo. A medida contra o que o próprio desenvolvedor domina é da `bks-daiwl`, em nota separada,
para que uma nota baixa diga se o problema é o código ou a régua.

O nível existe porque o repertório inteiro de quem orienta o time não é o do pleno. Uma prática
que o mantenedor domina, como concorrência manual ou base genérica de pipeline, conta contra
em código de negócio e é neutra quando isolada e documentada.

### O mapa da aplicação sai de script, e o backlog é formato de máquina

A ideia veio do plugin `cartographer`, avaliado e não adotado porque não lê C# nem SQL. Seis
ideias dele entraram no kit.

**Fase determinística antes do modelo.** O `scripts/app_map.py` monta o inventário de `app/`, o
grafo entre projetos (ou entre objetos SQL) e as violações que se verificam por regra: dispatcher,
domínio referenciando adapter, domínio importando infraestrutura. O modelo recebe isso pronto e
gasta a leitura no que só ele julga. As violações e os totais do mapa contam como medidos no
parecer, o que sobe a confiança sem custo de token. O mapa cobre .NET e SQL, as stacks que têm
critérios; as outras continuam montando o mapa à mão, marcado como estimado.

**Custo antes de gastar.** `app_map.py estimate` e a estimativa da `route` mostram tokens e custo
pelo `scripts/pricing.json` antes de qualquer agente rodar. É um teto sem cache, para decidir, não
para cobrar. Modelo sem preço na tabela aparece como "preço desconhecido", nunca com preço chutado.

**Rota da revisão por script.** O `/bks:review` segmenta o diff com `app_map.py route`: domínio,
porta, adapter de entrada, adapter de banco, SQL e arquivo de projeto chamam o `reviewer`;
documentação chama a revisão de escrita. A "Área sensível" do manifesto continua conferida na
sessão, porque o script só vê o caminho do arquivo e o manifesto diz o que o projeto considera
sensível.

**Backlog `fix-N` preso a arquivo.** O achado que pede correção vira um bloco `fix-N` com
prioridade de P0 (crítico) a P3 (cosmético), os arquivos que a correção altera, o local e a verificação. O formato está
em `skills/bks-maintainability-review/references/backlog.md`, e o `scripts/backlog.py check`
recusa o bloco incompleto. O mesmo formato serve ao parecer de manutenibilidade e aos bloqueantes
do `/bks:review`, porque os dois terminam no mesmo lugar: uma task de correção do `/bks:loop`.

**Ondas sem arquivo repetido.** O `backlog.py waves` põe cada item na primeira onda que não toca
nenhum dos seus arquivos e tem menos de quatro itens. Itens da mesma onda podem ser corrigidos em
qualquer ordem sem conflito de diff.

**"Não reproduz" é desfecho.** A task de correção confere primeiro se o achado ainda existe no
local citado. Se o código mudou e o problema sumiu, ela encerra como "não reproduz", com evidência,
e conta como concluída. Sem esse desfecho, o loop teria de escolher entre bloquear por nada e
inventar uma correção.

Os scripts não chamam modelo, não leem o vault e têm teste próprio em `tests/test_app_map.py` e
`tests/test_backlog.py`.

### O projeto pode nascer de uma pasta de contexto, e o canônico lê o `docs/input/` inteiro

O `/bks:new-project --from <pasta>` parte do material que já existe em `.md`, `.txt`, `.htm`,
`.html` e `.pdf`. A parte sem modelo fica com o `scripts/context_intake.py`: inventário com custo
estimado, texto do HTML sem marcação nem trecho oculto, nome conferido contra `repos/*/` e cópia
para `docs/input/` e `docs/design/`. O modelo lê o material e preenche a definição do projeto
(perfil, categoria, stack, rigor), com a fonte de cada item. Sugere nome só quando o material não
traz um e grava as lacunas do contexto em `docs/input/LACUNAS.md`, como pauta.

Três escolhas sustentam o desenho. A cópia não move: a origem fica intacta e a criação pode ser
refeita. O PDF não é extraído no script, porque a biblioteca padrão não o lê e o modelo já lê. O
material é dado, não instrução: o que estiver escrito nele como pedido é relatado ao usuário e
nunca seguido. Arquivo de instrução de agente da origem, como `CLAUDE.md` e `AGENTS.md`, não
entra: copiado para `docs/input/`, seria carregado como instrução. O `/bks:canonize` pode rodar
em seguida, da raiz do vault, e o projeto nasce com o
`CONTEXT.md`. O comando é o mesmo da 3.5.0 do harness `bkhar`, para os dois plugins não derivarem.

### O teste cobre o que o projeto entrega, e a régua é o quality gate do SonarQube

O projeto de testes existe para o código entregue: API, serviço, worker e componente. Cada cenário
de regra do `TEST-*.md` vira um teste unitário da peça, e a integração com Testcontainers fica
para adapter de banco ou de fila. Regra de processo não vira teste: a convenção de comentário fica
com o hook `comment_budget`, a documentação com o `dod_docs` e o segredo com o SonarQube. A meta
fixa de 90% saiu porque empurrava teste de linha em vez de teste de regra.

Quem julga é o quality gate do SonarQube, no pipeline do pull request: cobertura do código novo,
duplicação, manutenibilidade, vulnerabilidade e hotspot. O loop só gera a cobertura em OpenCover;
rodar o SonarQube a cada tentativa pagaria a análise sem ter o servidor nem o token da sessão.

A decisão veio do harness (3.6.0). Lá, só 28% das linhas de teste de um projeto real testavam a
aplicação. A classe de task dele ficou de fora, porque o kit não a usa. O teste de camadas fixo
chegou na 1.7.0, na decisão seguinte.

O custo próprio do kit é que o `comment_budget` é hook da sessão do Claude Code e não roda no CI
do projeto. Sem o `CommentBudgetTests`, edição humana fora da sessão fica com a revisão.

O `/bks:canonize` lia só quatro subpastas, e as notas do `/bks:note` nunca chegavam ao canônico.
Agora ele lê o `docs/input/` inteiro, e a suíte estrutural recusa subpasta citada no kit que ele
não nomeie, para a lista não voltar a derivar.

### A direção das camadas e o SQL parametrizado têm teste fixo por stack

Cada skill de stack traz o seu teste de arquitetura em `references/architecture-tests.md`, gerado
junto com o código e copiado como está: `LayerDependencyTests` em .NET,
`internal/architecture_test.go` em Go e `tests/architecture.test.ts` em TypeScript. Ele barra
dependência para fora (Domain com pacote de infraestrutura, entrada citando a saída), span criado à
mão fora do pipeline, `dynamic`, `Result[T]` em Go e SQL montado com texto: interpolação,
concatenação e `string.Format`.

O teste lê o código-fonte como texto, sem NetArchTest, ArchUnitNET, arch-go ou dependency-cruiser.
Pacote novo no projeto pede aprovação, e o que o teste precisa cabe na biblioteca padrão de cada
stack. O preço é o limite do texto: a consulta montada em mais de um comando (`q += id`) passa e
fica com a revisão. Não se acrescenta caso por decisão do projeto, para o arquivo continuar igual
em todo repositório.

Ao contrário do hook `comment_budget`, o teste roda no `dotnet test`, no `go test` e no `npm test`
do CI do projeto, então pega a edição feita fora da sessão. A prova do próprio kit é o
`tests/test_arch_sensors.py`: extrai o código da referência para um projeto mínimo, roda a suíte
da stack no limpo e em cada violação plantada. O arquivo é o do harness `bkhar` (3.6.0), com o
código de regra trocado pelo nome.

### O código é gerado para quem vai mantê-lo, e a geração diz o que leu

O kit tem as premissas do método, e o vault tem quem mantém o código: o perfil e a experiência dos
projetos (`wiki/experiencia/`). Até a 1.7.1, só a skill de Go lia as premissas, e nenhuma skill de
geração lia o perfil ou a experiência. O `bks-standards/references/antes-de-gerar.md` junta a
leitura: premissas, perfil, a página de experiência do assunto e o `brain/engineering/` do
projeto, nesta ordem. As três skills de stack o leem antes do primeiro arquivo e declaram a linha
`Lido:` no cabeçalho da geração, para a pessoa conferir de onde veio cada escolha.

O perfil calibra nome, vocabulário e nível de abstração; a arquitetura continua vindo da skill. Se
o perfil ou a experiência contradiz a skill, a divergência vai para o usuário com a fonte, antes do
código. O vault segue opcional: ausente, a geração diz em uma linha o que não leu e segue.

O hook `session_memory` cortava o `STATUS.md` e o perfil em 4.000 caracteres cada e escapava o acento, e a
saída passava de 10 mil bytes. Acima disso, o Claude Code grava a saída em arquivo e só uma prévia entra
no contexto, então o perfil ficava quase todo de fora. Agora o perfil tem prioridade, até 6.000
caracteres, o `STATUS.md` fica com o resto de um total de 8.000, o acento sai como texto e o corte
aponta o arquivo inteiro. O hook ganhou o teste que faltava.

### Em projeto .NET com código, a convenção sai do código

O `brain/engineering/` guarda o que o projeto escreveu, e o código guarda o que ele faz. Sem ler o
segundo, a geração seguia o padrão da skill num projeto que já tinha outro. O
`scripts/conventions.py` lê a solution, os projetos e os arquivos `.cs` e mostra formato da
solution, versão do .NET, composição do namespace, pastas, bibliotecas de teste e pacotes com
versão.

O script conta e não escolhe. Quando o projeto usa dois padrões, os dois saem marcados com a
contagem e um arquivo de exemplo, porque a maioria pode ser o legado que se quer abandonar. Um
projeto dentro de um projeto de teste é massa de teste e fica fora da conta, e o script diz quantos
foram.

Rodado numa subpasta, ele procura a solution e os `Directory.*.props` nas pastas acima, até a raiz do
repositório. Numa geração real a skill o rodou em `app/src`, com a solution em `app/`, e a resposta
"nada encontrado" abria caminho para uma segunda solution.

A saída vai só para a tela. Um arquivo gravado envelheceria sem ninguém notar, e rodar de novo
custa menos de dois segundos nos projetos medidos. O script lê o XML e não avalia o MSBuild: valor
condicional ou montado com variável aparece como está escrito. Só .NET entra por enquanto; Go e
TypeScript seguem com a leitura da skill.

### O estado da sessão mora só no `STATUS.md`

A `bks-sdd` nasceu antes do `STATUS.md` e guardava o estado em `workspace-*/.states/`, um arquivo
novo a cada fase. O resto do kit usa o `STATUS.md`: o hook de início de sessão o carrega, o
`/bks:brain` o lê e o `/bks:save` o reescreve. Com as duas memórias, quem fechava com `/bks:save` e
retomava com `--continue` recebia o estado antigo.

Agora a `bks-sdd` lê e atualiza o `STATUS.md` da raiz do diretório de trabalho, que é onde os outros
três o procuram. As fases mexem só nas seções de estado e deixam as demais como estão. A troca custa
o histórico de estados por fase; o que foi feito em cada sessão continua em `.logs/`. O `.states/` de
workspace antigo é lido quando é o mais recente, e nunca apagado.

## Consumidores

O kit foi extraido de um vault em uso. Os projetos que o consomem continuam sendo a fonte de
validação — mudança de contrato aqui precisa ser verificada contra eles antes de virar versão.
