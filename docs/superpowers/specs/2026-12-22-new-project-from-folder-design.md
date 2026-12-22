# `/bks:new-project --from <pasta>` — desenho curto

> 2026-12-22 · kit 1.5.0 · porte da 3.5.0 do harness (`bkhar`, commits `7555c89` e `a5dae34`)

## Intenção

Começar um projeto pelo material de contexto que já existe numa pasta (`.md`, `.txt`, `.htm`,
`.html`, `.pdf`), em vez de partir do zero. O comando lê o material e sugere o nome quando ele não
vem no material. Também preenche a definição do projeto (perfil, categoria, stack, rigor, eixos)
com a fonte de cada item, organiza os arquivos na estrutura de pastas do projeto e aponta as
lacunas.

## Objetivos

- Uma pasta gera um projeto. A regra "um projeto por vez" continua valendo.
- O comportamento do kit fica **igual** ao do harness, inclusive a oferta de rodar o
  `/bks:canonize` da raiz do vault logo depois do primeiro commit.
- A origem fica intacta: o comando copia, não move, e recusa sobrescrever no destino.

## Fora do escopo

- Criar vários projetos de uma pasta-mãe.
- Extrair texto de PDF no script, porque a biblioteca padrão não lê PDF e o modelo já lê.
- Ler `.docx`. O harness também não aceita esse formato no `--from`.

## Abordagens

1. Só o prompt: o agente copia na mão, e não há teste que pegue arquivo perdido ou sobrescrito.
2. **Prompt mais script de inventário e cópia** (escolhida): o script faz a parte mecânica com
   teste próprio, e o agente faz o julgamento. É o mesmo padrão do `app_map.py` e do `backlog.py`.
3. Script que também classifica os arquivos: descartada, porque classificar por nome de arquivo
   acerta pouco.

O harness já implementou a 2, e o pedido é o kit ficar igual.

## O que entra no kit

| Arquivo | Mudança |
|---|---|
| `commands/new-project.md` | `--from <pasta>` na abertura e a seção "Origem: pasta de contexto", com os passos 1 a 7 do harness e `/bkhar:` trocado por `/bks:` |
| `scripts/context_intake.py` | cópia do harness, com os subcomandos `scan`, `text`, `names` e `copy`, só biblioteca padrão |
| `tests/test_context_intake.py` | cópia do harness |
| `commands/canonize.md` | lê o `docs/input/` inteiro, `notas/` e `legado/` incluídas; começa pelo `scan`, lê HTML pelo `text` e consome a pauta do `docs/input/LACUNAS.md` |
| `tests/test_structure.py` | `test_canonize_reads_all_input`, adaptado aos nomes do kit |
| `docs/ARCHITECTURE.md` | seção "O projeto pode nascer de uma pasta de contexto, e o canônico lê o `docs/input/` inteiro" |
| `README.md`, `CHANGELOG.md`, `CLAUDE.md` | a 1.5.0; o `CLAUDE.md` passa a citar `python tests/test_context_intake.py` em "Antes de fechar" |
| `.claude-plugin/plugin.json`, `marketplace.json` | `1.5.0` |

O canonize ganha uma correção junto: hoje o `/bks:note` grava em `docs/input/notas/`, e o
`/bks:canonize` não lê essa pasta.

## Decisões minhas (passíveis de troca)

- **Branch `feat/1.5.0` a partir da `feat/maintainability-grafo`**, com o nome da versão, como a
  `feat/3.5.0` do harness. A 1.4.0 ainda não está na `main`, e esta mudança vira a 1.5.0 por
  cima dela.
- **Versão do script:** a do `a5dae34` do harness, que já ignora link e junção, tira o texto
  oculto do HTML e marca o material como dado, não instrução.
- **Sem ADR:** o kit registra decisão estrutural no `docs/ARCHITECTURE.md` e não tem a pasta
  `decisions/`.
- **Eval não roda:** `claude plugin eval .` custa crédito e o delta da 1.4.0 também segue sem
  medida. A 1.5.0 entra na mesma pendência.
- **A deleção de `skills/bks-sdd/SKILL.md` que está no working tree não é desta mudança:** não
  entra em commit nenhum.

## Prova antes de fechar

`python tests/test_structure.py`, `python tests/test_context_intake.py`,
`python tests/test_app_map.py` e `python tests/test_backlog.py`, todos com 0 falhas.

## O que fica com quem implementar

Adaptar os nomes `bkhar` para `bks` nos textos e testes e conferir que nenhuma referência ao
harness (equipe, `architect`, `tester`) sobrou no comando do kit.
