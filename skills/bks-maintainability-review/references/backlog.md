# Backlog de correção — o formato `fix-N`

O parecer em HTML é para o arquiteto ler. O backlog é para máquina: cada achado que pede correção
vira um bloco `fix-N` preso a arquivo, com prioridade de P0 (crítico) a P3 (cosmético). O
`scripts/backlog.py` valida o backlog e o organiza em ondas, e o `/bks:loop` executa cada item como
task de correção.

O parecer e o backlog saem juntos, com o mesmo nome e extensões diferentes:

```
outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.html
outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.backlog.md
```

## O bloco

Um bloco cercado por três crases, com a linguagem `fix-N`. O número é único no arquivo.

````
```fix-1
resumo: Domínio referencia Dapper
severidade: P1
eixo: A2
arquivos: app/Pedidos/src/Pedidos.Domain/Order.cs
local: app/Pedidos/src/Pedidos.Domain/Order.cs:2
descricao: |
  O domínio importa Dapper e passa a depender do driver de banco.
  Trocar o acesso a dados obriga a recompilar o domínio.
correcao: Mover a consulta para o adapter de saída e expor uma porta em Ports/Outbound.
verificacao: Teste de arquitetura recusa using de Dapper no projeto Domain.
```
````

| Chave | Obrigatória | O que guarda |
| --- | --- | --- |
| `resumo` | sim | uma linha que nomeia o problema |
| `severidade` | sim | `P0`, `P1`, `P2` ou `P3`, pela régua abaixo |
| `eixo` | não | eixo da rubrica (`A1`–`A12`) ou premissa (`P01`–`P18`) do achado |
| `arquivos` | sim | caminhos relativos à raiz do projeto, separados por vírgula: o que a correção altera |
| `local` | sim | `arquivo:linha` onde o achado se vê |
| `descricao` | não | o problema e o custo dele para quem mantém |
| `correcao` | sim | a ação concreta |
| `verificacao` | sim | o que prova que a correção funcionou; vira o cenário da task |

Valor de várias linhas usa `chave: |` e as linhas seguintes recuadas. Chave fora da tabela é erro.

## A régua P0–P3

A prioridade sai da severidade do achado no parecer, com um degrau a mais para o que não pode
esperar.

| Prioridade | Quando | Severidade no parecer |
| --- | --- | --- |
| `P0` | crítico: segredo exposto, perda ou vazamento de dado, premissa não negociável quebrada em produção | Alta, com risco imediato |
| `P1` | alto: a próxima mudança no trecho tende a regredir, ou a camada está invertida | Alta |
| `P2` | médio: custo de leitura ou de teste acima do repertório do pleno | Média |
| `P3` | cosmético: nome, formatação, comentário | Baixa |

## Validação e ondas

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py check <arquivo> --repo .
python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py waves <arquivo> [--only P0,P1] [--ids fix-1,fix-3]
```

O `check` recusa bloco sem chave obrigatória, severidade fora da régua, id repetido e, com
`--repo`, arquivo citado que não existe. Backlog que não passa no `check` não é entregue.

O `waves` ordena por prioridade e número e põe cada item na primeira onda que não tem nenhum dos
seus arquivos e tem menos de quatro itens. Dois itens da mesma onda nunca tocam o mesmo arquivo, e
podem ser corrigidos em qualquer ordem.

## "Não reproduz" é desfecho válido

A task de correção começa conferindo se o achado existe no `local` citado. Se o código mudou e o
problema sumiu, a task encerra como **não reproduz**, com a evidência, e isso conta como concluída.
Corrigir à força um achado que não existe mais só produz diff sem motivo.
