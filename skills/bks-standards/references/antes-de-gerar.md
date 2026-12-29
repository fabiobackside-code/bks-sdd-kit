# Antes de gerar: o que ler sobre quem vai manter o código

O código sai para uma pessoa que vai ler, manter e defender aquilo. As skills de stack dizem a
forma; estes arquivos dizem para quem. Leia nesta ordem, antes do primeiro arquivo gerado.

| # | Arquivo | O que ele decide | Se não existir |
|---|---|---|---|
| 1 | `bks-premises.md`, nesta skill | o método: a solução mais simples que resolve, o padrão-base e o que é custo | sempre existe, vem com o kit |
| 2 | `${BKS_VAULT}/workbench/profile.md` | quem mantém: a stack que domina, o vocabulário, o nível de abstração que aceita, o que já viu dar errado | siga sem ele |
| 3 | `${BKS_KNOWLEDGE}/wiki/experiencia/` | o que os projetos dessa pessoa já decidiram, descartaram e reverteram | siga sem ele |
| 4 | `brain/engineering/` do projeto | o que este projeto firmou | siga sem ele |
| 5 | a saída do `conventions.py`, em projeto .NET que já tem código | o que o código deste projeto já pratica: solution, versão do .NET, namespace, pastas, teste e pacotes | projeto novo: vale a convenção da skill |

Vault ausente não bloqueia. Sem `${BKS_VAULT}` ou sem `${BKS_KNOWLEDGE}`, diga em uma linha o que
não foi lido e siga com o kit.

## Como cada um entra na geração

**O perfil calibra o código, não a arquitetura.** Ele decide o nome que a pessoa reconhece, o
idioma do comentário e o quanto explicar no `README.md`. Também diz quando uma abstração é peso:
quem vem de transação bancária lê `PipelineResult` de primeira, e uma camada que só repassa a
chamada é ruído. A arquitetura continua vindo da skill.

**A experiência abre só a página do assunto.** Em `wiki/experiencia/`, abra a que a geração toca:
`arquitetura.md`, `teste.md`, `infra.md` ou `processo.md`. Não leia todas. O que ali consta como
descartado ou revertido não se repete. Para cada decisão, a página aponta o ADR de origem.

**O código existente dita a forma.** O comando do `conventions.py` está na regra zero da
`bks-dotnet-solutions`; ele só lê e mostra na tela. Siga o que ele mostrar: mesmo formato de
solution, mesmo padrão de namespace, mesmo framework de teste, mesma versão de pacote. Item marcado
`DIVERGE` tem mais de um padrão em uso: veja qual vale na aplicação que você vai tocar e, se ela
também misturar, pergunte. Padrão que contraria uma restrição da skill, como um dispatcher já
instalado, segue a regra da divergência, abaixo.

**Divergência vai para o usuário antes do código.** Se o perfil ou a experiência contradiz a skill,
mostre as duas posições com a fonte de cada uma e pergunte. Não escolha em silêncio. A ordem de
autoridade é a da `bks-standards`: o projeto vence o kit.

## Declare o que leu

O cabeçalho que antecede o código traz uma linha `Lido:` com os arquivos desta tabela que existiam
a página de experiência aberta e o `conventions.py`, quando rodou. Assim a pessoa vê de onde veio cada escolha e confere.

Nada do perfil nem da experiência vai para o código, o `README.md` ou o `ARCHITECTURE.md` do
projeto: nome de pessoa, de cliente ou de outro projeto fica onde está.
