"""Testes do scripts/backlog.py: validação dos blocos fix-N e montagem das ondas.

Uso: python tests/test_backlog.py
"""
import io
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import backlog  # noqa: E402

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        print('  FALHA %s' % name)
        if detail:
            print('          %s' % detail)
        failures.append(name)


def block(n, sev, files, extra=''):
    return ('```fix-%d\nresumo: item %d\nseveridade: %s\neixo: A3\narquivos: %s\nlocal: %s:10\n'
            'descricao: |\n  primeira linha\n  segunda linha\ncorrecao: corrigir\n'
            'verificacao: teste verde\n%s```\n\n' % (n, n, sev, files, files.split(',')[0].strip(), extra))


def items_of(text):
    items, errors = backlog.parse(text)
    return items, backlog.validate(items, errors)


def test_check(repo):
    print('\nvalidação')
    items, errors = items_of('# Backlog\n\n' + block(1, 'P1', 'a.cs') + block(2, 'P3', 'b.cs, c.cs'))
    check('backlog válido passa', not errors, errors)
    check('valor de várias linhas é preservado', items[0]['descricao'] == 'primeira linha\nsegunda linha',
          repr(items[0].get('descricao')))
    check('arquivos separados por vírgula', backlog.files_of(items[1]) == ['b.cs', 'c.cs'])
    _, errors = items_of(block(1, 'P1', 'a.cs') + block(1, 'P2', 'b.cs'))
    check('id repetido recusa', any('id repetido' in e for e in errors), errors)
    _, errors = items_of(block(1, 'P5', 'a.cs'))
    check('severidade fora de P0–P3 recusa', any('fora de P0' in e for e in errors), errors)
    _, errors = items_of('```fix-1\nresumo: x\nseveridade: P1\n```\n')
    check('falta obrigatória recusa', any('falta arquivos' in e for e in errors)
          and any('falta verificacao' in e for e in errors), errors)
    _, errors = items_of(block(1, 'P1', 'a.cs', 'prazo: amanha\n'))
    check('chave desconhecida recusa', any('chave desconhecida prazo' in e for e in errors), errors)
    _, errors = items_of('```fix-1\nresumo: x\n')
    check('bloco sem fechamento recusa', any('sem fechamento' in e for e in errors), errors)
    _, errors = items_of('# vazio\n')
    check('arquivo sem bloco recusa', any('nenhum bloco' in e for e in errors), errors)
    with io.open(os.path.join(repo, 'a.cs'), 'w', encoding='utf-8') as fh:
        fh.write('class A {}')
    items, errs = backlog.parse(block(1, 'P1', 'a.cs') + block(2, 'P1', 'sumiu.cs'))
    errors = backlog.validate(items, errs, repo)
    check('com --repo, arquivo ausente recusa', any('sumiu.cs' in e for e in errors)
          and not any('a.cs não existe' in e for e in errors), errors)


def test_waves():
    print('\nondas')
    text = (block(1, 'P2', 'a.cs') + block(2, 'P0', 'a.cs') + block(3, 'P1', 'b.cs')
            + block(4, 'P3', 'c.cs') + block(5, 'P1', 'd.cs') + block(6, 'P1', 'e.cs') + block(7, 'P2', 'f.cs'))
    items, _ = backlog.parse(text)
    result = [[it['id'] for it in w] for w in backlog.waves(items)]
    check('P0 abre a primeira onda', result[0][0] == 'fix-2', result)
    check('arquivo repetido vai para outra onda',
          not any('fix-1' in w and 'fix-2' in w for w in result), result)
    check('onda respeita o teto de quatro itens', all(len(w) <= backlog.WAVE_LIMIT for w in result), result)
    check('todo item entra em alguma onda', sorted(sum(result, [])) == sorted(it['id'] for it in items))
    only = [[it['id'] for it in w] for w in backlog.waves(items, only={'P0'})]
    check('--only filtra por severidade', only == [['fix-2']], only)
    ids = [[it['id'] for it in w] for w in backlog.waves(items, ids={'fix-1', 'fix-4'})]
    check('--ids filtra por id', ids == [['fix-1', 'fix-4']], ids)


def test_cli(repo):
    print('\nlinha de comando')
    path = os.path.join(repo, 'backlog.md')
    with io.open(path, 'w', encoding='utf-8') as fh:
        fh.write(block(1, 'P1', 'a.cs') + block(2, 'P1', 'a.cs'))
    check('check sai 0 com backlog válido', backlog.main(['check', path, '--repo', repo]) == 0)
    check('waves --json sai 0', backlog.main(['waves', path, '--json']) == 0)
    with io.open(path, 'a', encoding='utf-8') as fh:
        fh.write('```fix-3\nresumo: x\n```\n')
    check('check sai 1 com backlog inválido', backlog.main(['check', path]) == 1)
    check('arquivo inexistente sai 1', backlog.main(['check', os.path.join(repo, 'nada.md')]) == 1)


def main():
    print('testes do backlog.py')
    repo = tempfile.mkdtemp()
    try:
        test_check(repo)
        test_waves()
        test_cli(repo)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
