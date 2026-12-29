"""Testes do scripts/conventions.py: o que o projeto .NET já pratica, com a origem de cada item.

Monta projetos de exemplo em diretório temporário, com divergências plantadas.

Uso: python tests/test_conventions.py
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'conventions.py')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import conventions  # noqa: E402

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        print('  FALHA %s' % name)
        if detail != '':
            print('          %s' % (detail,))
        failures.append(name)


MODERN = {
    'Pedidos.slnx': '<Solution />\n',
    'Directory.Build.props':
        '<Project><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>\n',
    'Directory.Packages.props':
        '<Project><ItemGroup><PackageVersion Include="Dapper" Version="2.1.35" />'
        '<PackageVersion Include="xunit" Version="2.9.0" />'
        '<PackageVersion Include="NaoUsado" Version="1.0.0" /></ItemGroup></Project>\n',
    'src/Pedidos.Domain/Pedidos.Domain.csproj': '\ufeff<Project Sdk="Microsoft.NET.Sdk" />\n',
    'src/Pedidos.Domain/Core/Entities/Order.cs':
        '// namespace Comentario;\nnamespace Pedidos.Domain.Core.Entities;\npublic record Order;\n',
    'src/Pedidos.Domain/Ports/IOrders.cs': 'namespace Pedidos.Domain.Ports;\npublic interface IOrders { }\n',
    'src/Pedidos.Domain/obj/Gen.cs': 'namespace Lixo\n{\n}\n',
    'src/Pedidos.Domain/Form.Designer.cs': 'namespace Lixo\n{\n}\n',
    'src/Pedidos.Adapters/Pedidos.Adapters.csproj':
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><RootNamespace>Pedidos.Infra</RootNamespace></PropertyGroup>'
        '<ItemGroup><PackageReference Include="Dapper" />'
        '<!-- <PackageReference Include="MediatR" Version="12.0.0" /> --></ItemGroup></Project>\n',
    'src/Pedidos.Adapters/Outbound/Repo.cs': 'namespace Pedidos.Infra.Outbound;\npublic class Repo { }\n',
    'tests/Pedidos.Tests/Pedidos.Tests.csproj':
        '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup><PackageReference Include="xunit" />'
        '<PackageReference Include="NSubstitute"><Version>5.1.0</Version></PackageReference>'
        '</ItemGroup></Project>\n',
    'tests/Pedidos.Tests/OrderTests.cs': 'namespace Pedidos.Tests;\npublic class OrderTests { }\n',
    'tests/Pedidos.Tests/Fixtures/Ruim/Ruim.csproj':
        '<Project><PropertyGroup><TargetFramework>net5.0</TargetFramework></PropertyGroup></Project>\n',
    'tests/Pedidos.Tests/Fixtures/Ruim/Ruim.cs': 'namespace Ruim\n{\n}\n',
    'docs/input/antigo/Antigo.sln': '\n',
    'docs/input/antigo/Antigo.csproj': '<Project><PropertyGroup><TargetFramework>net6.0</TargetFramework>'
                                       '</PropertyGroup></Project>\n',
}

MIXED = {
    'A.sln': '\n',
    'B.slnx': '<Solution />\n',
    'A/A.csproj': '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFrameworks>net8.0;net10.0</TargetFrameworks>'
                  '</PropertyGroup><ItemGroup><PackageReference Include="Dapper" Version="2.1.35" />'
                  '<PackageReference Include="xunit" Version="2.9.0" /></ItemGroup></Project>\n',
    'A/One.cs': 'namespace A;\n',
    'A/Deep/Two.cs': 'namespace Outro.Lugar\n{\n}\n',
    'A/Domains/Core/Three.cs': 'namespace Domains.Core;\n',
    'A/main/Four.cs': 'namespace A.Main;\n',
    'A/Flat/Five.cs': 'namespace A;\n',
    'A.Tests/A.Tests.csproj': '<Project Sdk="Microsoft.NET.Sdk" />\n',
    'Legado/Legado.csproj':
        '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><PropertyGroup>'
        '<TargetFrameworkVersion>v4.7</TargetFrameworkVersion></PropertyGroup></Project>\n',
    'Legado/packages.config': '<packages><package id="dapper" version="1.50.2" />'
                              '<package id="NUnit" version="3.12.0" /></packages>\n',
    'Quebrado/Quebrado.csproj': '<Project><ItemGroup>\n',
}


@contextlib.contextmanager
def project(files):
    base = tempfile.mkdtemp()
    try:
        for path, text in files.items():
            full = os.path.join(base, *path.split('/'))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with io.open(full, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
        yield base
    finally:
        shutil.rmtree(base, ignore_errors=True)


def run(*args):
    return subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True, encoding='utf-8')


def test_modern():
    print('\nprojeto coerente')
    with project(MODERN) as base:
        d = conventions.extract(base)
        check('solution com a origem, sem o material de docs/', d['solution'] == {'.slnx': ['Pedidos.slnx']}, d['solution'])
        check('versão do .NET herdada do Directory.Build.props',
              d['dotnet'] == {'net10.0': ['Directory.Build.props']}, d['dotnet'])
        check('namespace por arquivo, sem obj/, gerado nem comentário',
              {k: len(v) for k, v in d['namespace_forma'].items()} == {'namespace X;': 4}, d['namespace_forma'])
        check('namespace segue a pasta, com RootNamespace',
              {k: len(v) for k, v in d['namespace_pasta'].items()} == {'projeto + pasta': 4}, d['namespace_pasta'])
        check('pastas de cada projeto', d['pastas'].get('src/Pedidos.Domain/Pedidos.Domain.csproj')
              == ['Core/Entities', 'Ports'], d['pastas'])
        check('framework de teste com a origem',
              d['teste'].get('framework') == {'xunit': ['tests/Pedidos.Tests/Pedidos.Tests.csproj']}, d['teste'])
        check('biblioteca de dublê', list(d['teste'].get('dublê', {})) == ['NSubstitute'], d['teste'])
        check('versão central, com a origem no Directory.Packages.props',
              d['pacotes'].get('Dapper') == {'2.1.35': ['Directory.Packages.props']}, d['pacotes'])
        check('versão em elemento filho', list(d['pacotes'].get('NSubstitute', {})) == ['5.1.0'], d['pacotes'])
        check('pacote comentado ou só declarado no central fica de fora',
              not {'MediatR', 'NaoUsado'} & set(d['pacotes']), sorted(d['pacotes']))
        check('projeto de fixture dentro de projeto de teste fica fora da conta, e é declarado',
              d['fixtures'] == ['tests/Pedidos.Tests/Fixtures/Ruim/Ruim.csproj'] and len(d['projetos']) == 3, d['projetos'])
        only = conventions.extract(os.path.join(base, 'src', 'Pedidos.Adapters'))
        check('apontado para uma aplicação, ainda lê a configuração das pastas acima',
              list(only['dotnet']) == ['net10.0'] and list(only['pacotes'].get('Dapper', {})) == ['2.1.35'], only)
        check('apontado para uma aplicação, acha a solution da pasta acima',
              only['solution'] == {'.slnx': ['../../Pedidos.slnx']}, only['solution'])
        with open(os.path.join(base, 'src', 'Perto.sln'), 'w', encoding='utf-8'):
            pass
        near = conventions.extract(os.path.join(base, 'src', 'Pedidos.Adapters'))
        check('entre duas solutions acima, fica a mais próxima',
              near['solution'] == {'.sln': ['../Perto.sln']}, near['solution'])
        os.remove(os.path.join(base, 'src', 'Perto.sln'))
        os.mkdir(os.path.join(base, 'src', '.git'))
        stop = conventions.extract(os.path.join(base, 'src', 'Pedidos.Adapters'))
        check('a busca da solution não sai do repositório', stop['solution'] == {}, stop['solution'])
        os.rmdir(os.path.join(base, 'src', '.git'))
        r = run(base)
        check('sai 0, com acento e sem divergência', r.returncode == 0 and 'convenções' in r.stdout
              and 'DIVERGE' not in r.stdout, r.stdout + r.stderr)
        check('não grava nada no projeto',
              sum(len(f) for _, _, f in os.walk(base)) == len(MODERN))


def test_mixed():
    print('\nprojeto com divergência')
    with project(MIXED) as base:
        d = conventions.extract(base)
        check('os dois formatos de solution', set(d['solution']) == {'.sln', '.slnx'}, d['solution'])
        check('multi-target e .NET Framework', set(d['dotnet']) == {'net8.0;net10.0', 'v4.7', 'não declarada'}, d['dotnet'])
        check('packages.config soma com PackageReference, sem diferenciar caixa',
              len(d['pacotes'].get('Dapper', {})) == 2, d['pacotes'])
        check('dois frameworks de teste', set(d['teste'].get('framework', {})) == {'xunit', 'NUnit'}, d['teste'])
        check('cada padrão de namespace é nomeado, com o arquivo',
              d['namespace_pasta'] == {'projeto + pasta': ['A/One.cs', 'A/main/Four.cs'], 'outro': ['A/Deep/Two.cs'],
                                       'só a pasta': ['A/Domains/Core/Three.cs'], 'só o projeto': ['A/Flat/Five.cs']},
              d['namespace_pasta'])
        check('arquivo ilegível é declarado', d['nao_lidos'] == ['Quebrado/Quebrado.csproj'], d['nao_lidos'])
        out = run(base).stdout
        for label in ('solution', 'namespace, forma', 'teste, framework', 'Dapper'):
            check('a tela acusa a divergência: %s' % label,
                  any(label in line and 'DIVERGE' in line for line in out.splitlines()), out)
        check('a tela cita o arquivo não lido', 'Quebrado/Quebrado.csproj' in out, out)


def test_nested_app():
    print('\naplicação na raiz com os testes embaixo')
    with project({'App.csproj': '<Project Sdk="Microsoft.NET.Sdk" />\n',
                  'tests/App.Tests/App.Tests.csproj': '<Project><ItemGroup><PackageReference Include="xunit" '
                                                      'Version="2.9.0" /></ItemGroup></Project>\n'}) as base:
        d = conventions.extract(base)
        check('projeto de teste abaixo da aplicação conta', len(d['projetos']) == 2 and not d['fixtures'], d['projetos'])


def test_empty():
    print('\nprojeto vazio e caminho errado')
    with project({'README.md': '# x\n'}) as base:
        r = run(base)
        check('projeto sem código não bloqueia', r.returncode == 0 and 'nenhum .csproj' in r.stdout, r.stdout + r.stderr)
        r = run(os.path.join(base, 'nada'))
        check('pasta inexistente sai 1 com mensagem', r.returncode == 1 and 'nada' in r.stderr, r.stderr)


def main():
    print('testes do conventions.py')
    for fn in (test_modern, test_mixed, test_nested_app, test_empty):
        fn()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
