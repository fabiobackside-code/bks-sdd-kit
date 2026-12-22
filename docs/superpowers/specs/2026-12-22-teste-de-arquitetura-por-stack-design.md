# Teste de arquitetura fixo por stack (1.7.0)

## Intenção

A 1.6.0 tirou do kit o teste de camadas, porque o kit não tinha o arquivo em nenhuma stack. Sem
ele, a direção das camadas e o SQL parametrizado ficavam só com a revisão e com hook de sessão, que
não roda no CI do projeto. A 1.7.0 traz do harness `bkhar` (commit `57cf6bf`) o teste corrigido
das três stacks.

## O que entra

- `references/architecture-tests.md` em `bks-dotnet-solutions`, `bks-go-solutions` e
  `bks-typescript-solutions`, copiado do harness com o código de regra trocado pelo nome.
- A skill de cada stack exige o arquivo: regra 42 e checklist no .NET, item 14 e proibição no Go,
  passo da fase 5 no TypeScript.
- A `bks-tests` volta a ter a pasta `Architecture/`.
- `tests/test_arch_sensors.py`: monta um projeto mínimo por stack e prova que o limpo passa e que
  cada violação plantada é barrada.
- A suíte estrutural confere a referência, a exigência na skill e a citação da prova na
  documentação.

## Fora

- Pacote de análise (NetArchTest, ArchUnitNET, arch-go, dependency-cruiser).
- Caso acrescentado por projeto.
- A consulta montada em mais de um comando, que fica com a revisão.

## Abordagens

1. Portar o arquivo do harness como está, com o nome da regra no lugar do código. Escolhida: a
   prova já existe e os dois plugins não derivam.
2. Escrever um teste próprio do kit. Descartada: duplicaria a prova e abriria deriva.
3. Deixar só com a revisão. Descartada: é o estado da 1.6.0, que não pega edição fora da sessão.
