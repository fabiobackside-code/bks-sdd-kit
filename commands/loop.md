---
description: LOOP-4 — implementa uma task sob goals verificáveis (build limpo, testes verdes, cenários cobertos) em no máximo 4 tentativas.
---

# LOOP-4 — Implementação com Goals (máx 4 tentativas)

GOAL padrão (ajuste por task):
  G1. dotnet build sem erros e sem warnings novos
  G2. dotnet test 100% verde, com a cobertura gerada em OpenCover (a porcentagem é do quality
      gate do SonarQube, no pipeline do pull request, não do loop)
  G3. todos os cenários do TEST-[feature].md cobertos
  G4. código respeita brain/engineering/ do projeto (calisthenics + hexagonal)

TASK DE CORREÇÃO (item fix-N de um backlog do /bks:review ou do
/bks:maintainability):
  0. Antes de tudo, conferir se o achado existe no `local` citado.
     SE não existe mais:
       -> encerrar como NÃO REPRODUZ: registrar em sessions/ o que
          foi lido e por que o achado sumiu, reportar e PARAR (OK).
          Não reproduz conta como concluída e libera a onda seguinte.
     SENÃO: o G3 passa a ser a `verificacao` do item, e só os
     arquivos do campo `arquivos` podem mudar.

PROTOCOLO:
  tentativa = 1
  ENQUANTO tentativa <= 4:
    1. Implementar/corrigir a task atual
    2. Executar: dotnet build ; dotnet test
    3. Auditar G3 e G4 explicitamente
    4. SE todos os goals passaram:
         -> atualizar PROGRESS, rodar /bks:save, reportar e PARAR (OK)
    5. SENÃO:
         -> registrar em sessions/ o erro e a hipótese de correção
         -> tentativa = tentativa + 1
  SE tentativa > 4:
    -> PARAR. Gerar outputs/BLOQUEIO-[task].md com: goal que
       falhou, erro exato, o que foi tentado nas 4 rodadas e a
       pergunta objetiva que você precisa que EU responda.

DESFECHOS: passou, bloqueada (BLOQUEIO gerado) ou não reproduz.

PROIBIDO: 5ª tentativa, relaxar o goal, marcar como concluído
com teste falhando, ou "corrigir" achado que não reproduz.
