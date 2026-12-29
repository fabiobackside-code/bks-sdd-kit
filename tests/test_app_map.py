"""Testes do scripts/app_map.py: inventário, mapa, estimativa, rota e retomada.

Monta um projeto de exemplo em diretório temporário, com três violações
plantadas, e confere o que o script mede sem chamar modelo.

Uso: python tests/test_app_map.py
"""
import io
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import app_map  # noqa: E402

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


def raises(fn):
    try:
        fn()
    except app_map.MapError:
        return True
    return False


FILES = {
    'STATUS.md': '# STATUS\n',
    'app/Pedidos/Pedidos.slnx': '<Solution />\n',
    'app/Pedidos/src/Pedidos.Api/Pedidos.Api.csproj':
        '<Project Sdk="Microsoft.NET.Sdk.Web"><ItemGroup>'
        '<PackageReference Include="MediatR" Version="12.0.0" />'
        '<ProjectReference Include="..\\Pedidos.Domain\\Pedidos.Domain.csproj" />'
        '</ItemGroup></Project>\n',
    'app/Pedidos/src/Pedidos.Api/Program.cs':
        'var app = WebApplication.Create();\napp.MapGet("/", () => "ok");\napp.Run();\n',
    'app/Pedidos/src/Pedidos.Domain/Pedidos.Domain.csproj':
        '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup>'
        '<ProjectReference Include="..\\Pedidos.Adapters\\Pedidos.Adapters.csproj" />'
        '</ItemGroup></Project>\n',
    'app/Pedidos/src/Pedidos.Domain/Order.cs':
        'using System;\nusing Dapper;\nnamespace Pedidos.Domain;\npublic sealed record Order(Guid Id);\n',
    'app/Pedidos/src/Pedidos.Adapters/Pedidos.Adapters.csproj': '<Project Sdk="Microsoft.NET.Sdk" />\n',
    'app/Pedidos/src/Pedidos.Adapters/Outbound/OrderRepository.cs':
        'using Dapper;\nnamespace Pedidos.Adapters.Outbound;\npublic class OrderRepository { }\n',
    'app/db/tables.sql': 'CREATE TABLE dbo.orders (id int);\n',
    'app/db/procs.sql': 'CREATE OR ALTER PROCEDURE dbo.list_orders AS SELECT id FROM dbo.orders;\n',
    'docs/nota.md': '# nota\n',
}


def build(base):
    for path, text in FILES.items():
        full = os.path.join(base, *path.split('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with io.open(full, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)


def test_inventory(repo):
    print('\ninventário')
    apps = {a['nome']: a for a in app_map.inventory(repo)}
    check('acha a solução .NET e a pasta SQL', set(apps) == {'pedidos', 'db'}, sorted(apps))
    check('a solução é API', apps.get('pedidos', {}).get('tipos') == ['api'], apps.get('pedidos'))
    check('a pasta SQL usa os critérios sql.md', apps.get('db', {}).get('criterios') == 'sql.md')
    empty = tempfile.mkdtemp()
    check('sem app/ recusa com mensagem', raises(lambda: app_map.inventory(empty)))
    shutil.rmtree(empty)


def test_map(repo):
    print('\nmapa')
    data = app_map.build_map(repo, 'pedidos')
    rules = sorted(v['regra'] for v in data['violacoes'])
    check('acha o MediatR', 'dispatcher' in rules, rules)
    check('acha o domínio referenciando o adapter', 'dependencia-invertida' in rules, rules)
    check('acha o using Dapper no domínio',
          any(v['regra'] == 'dominio-com-infra' and v['detalhe'] == 'using Dapper' for v in data['violacoes']))
    check('Dapper no adapter não é violação',
          not any('OrderRepository' in v['onde'] for v in data['violacoes']))
    check('aresta Domain -> Adapters no grafo', ['Pedidos.Domain', 'Pedidos.Adapters'] in data['arestas'])
    out = os.path.join(repo, 'outputs', 'maintainability', 'map')
    check('grava .json e .mmd', os.path.isfile(os.path.join(out, 'pedidos.json'))
          and os.path.isfile(os.path.join(out, 'pedidos.mmd')))
    sql = app_map.build_map(repo, 'db')
    check('SQL: procedure aponta para a tabela', ['dbo.list_orders', 'dbo.orders'] in sql['arestas'], sql['arestas'])
    check('aplicação fora do inventário recusa', raises(lambda: app_map.build_map(repo, 'nada')))


def test_estimate(repo):
    print('\nestimativa')
    est = app_map.estimate(repo, ['pedidos'])
    check('estima só a aplicação pedida', [r['app'] for r in est['aplicacoes']] == ['pedidos'])
    check('modelo padrão tem preço no pricing.json', est['preco_conhecido'] and est['total']['usd'] is not None)
    check('alias resolve o preço', app_map.load_price('claude-haiku-4-5-20251001')
          == app_map.load_price('claude-haiku-4-5') is not None)
    check('modelo desconhecido não inventa preço',
          app_map.estimate(repo, ['pedidos'], 'modelo-x')['total']['usd'] is None)


def test_route(repo):
    print('\nrota da revisão')
    r = app_map.route(repo, ['app/Pedidos/src/Pedidos.Domain/Order.cs',
                             'app/Pedidos/src/Pedidos.Adapters/Outbound/OrderRepository.cs'])
    segs = [x['segmento'] for x in r['arquivos']]
    check('domínio e adapter de banco segmentados', segs == ['dominio', 'adapter-saida-banco'], segs)
    check('segmento sensível chama o reviewer', r['revisores'] == ['reviewer'])
    check('motivo cita o arquivo', any('Order.cs' in m for m in r['motivos']['reviewer']))
    docs = app_map.route(repo, ['docs/nota.md'])
    check('só documentação não chama o reviewer', docs['revisores'] == [] and docs['escrita'])
    check('estimativa zera sem revisor', docs['estimativa']['tokens_entrada'] == 0)
    check('SQL chama o reviewer', app_map.route(repo, ['app/db/procs.sql'])['revisores'] == ['reviewer'])


def test_run(repo):
    print('\nretomada')
    app_map.run_start(repo, ['pedidos', 'db'])
    check('start com pendência recusa', raises(lambda: app_map.run_start(repo, ['db'])))
    check('done sem parecer gravado recusa',
          raises(lambda: app_map.run_done(repo, 'pedidos', 'outputs/maintainability/x.html')))
    report = os.path.join(repo, 'outputs', 'maintainability', 'pedidos_api_2026-12-09.html')
    with io.open(report, 'w', encoding='utf-8') as fh:
        fh.write('<html></html>')
    data = app_map.run_done(repo, 'pedidos', 'outputs/maintainability/pedidos_api_2026-12-09.html')
    check('done marca só a aplicação concluída', app_map.pending(data) == ['db'], app_map.pending(data))
    check('show sai 0 com pendência', app_map.main(['run', 'show', repo]) == 0)
    check('start fora do inventário recusa',
          app_map.main(['run', 'discard', repo]) == 0 and raises(lambda: app_map.run_start(repo, ['nada'])))
    check('show sai 1 sem execução', app_map.main(['run', 'show', repo]) == 1)
    with io.open(app_map.run_path(repo), 'w', encoding='utf-8') as fh:
        json.dump({'inicio': 'x', 'apps': {'db': {'estado': 'feito'}}}, fh)
    check('execução completa não bloqueia start', bool(app_map.run_start(repo, ['db'])))


def main():
    print('testes do app_map.py')
    repo = tempfile.mkdtemp()
    try:
        build(repo)
        for fn in (test_inventory, test_map, test_estimate, test_route, test_run):
            fn(repo)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
