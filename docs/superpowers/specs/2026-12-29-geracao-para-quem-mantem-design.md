# A geração lê quem vai manter o código (1.8.0)

## Intenção

O código gerado precisa ser legível e mantível por quem o assume. O padrão dessa pessoa está nas
skills, mas o perfil e a experiência dos projetos, que vivem no vault, não entravam na geração:

- só a skill de Go lia as premissas;
- nenhuma skill lia a `wiki/experiencia/`;
- o hook de sessão passava de 10 mil bytes e ia para arquivo, deixando o perfil fora do contexto.

## O que entra

- `bks-standards/references/antes-de-gerar.md`: a ordem de leitura (premissas, perfil, página de
  experiência do assunto, `brain/engineering/`), o papel de cada um e a linha `Lido:` no cabeçalho.
- As três skills de stack leem esse arquivo antes do primeiro arquivo gerado.
- `session_memory` com orçamento: perfil primeiro, até 6.000 caracteres; o `STATUS.md` com o resto de
  8.000; acento como texto; corte apontando o arquivo. Ganha teste.
- `CLAUDE.md` corrigido: de onde o plugin é lido depende da instalação.

## Fora

- O vault como requisito: ausente, a geração segue com o kit e diz o que não leu.
- Copiar perfil ou experiência para o kit, que é público.
- Prova de efeito por eval, que segue sem autenticar.

## Abordagens

1. Uma referência comum em `bks-standards`, citada pelas três skills. Escolhida: um lugar só para a
   regra, como as premissas.
2. Repetir a leitura em cada skill. Descartada: três textos para derivar.
3. Só aumentar o hook. Descartada: estoura o limite de contexto e não diz à skill o que fazer com o
   perfil.
