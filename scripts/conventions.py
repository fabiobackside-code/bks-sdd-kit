#!/usr/bin/env python3
"""Convenções que um projeto .NET já pratica, para a geração seguir. Só lê e mostra na tela.

Uso:
  conventions.py [PASTA]      formato da solution, versão do .NET, namespace, pastas, teste e pacotes

Item com mais de um valor sai como DIVERGE, com a contagem e a origem; o script não escolhe.
A pasta docs/ da raiz fica de fora: guarda material de referência, não o código do projeto.
"""
import argparse
import io
import os
import re
import sys
import xml.etree.ElementTree as ET

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')

SKIP_DIRS = {'bin', 'obj', 'node_modules', 'TestResults', 'packages', 'dist', 'vendor'}
GENERATED = ('.g.cs', '.g.i.cs', '.designer.cs')
NAMESPACE = re.compile(r'^[ \t]*namespace[ \t]+([\w.]+)[ \t]*(;?)', re.M)
SOLUTION_SUFFIXES = ('.sln', '.slnx')
FOLDER_DEPTH = 2
MAX_SHOWN = 12
PROJECT_AND_FOLDER, ONLY_FOLDER, ONLY_PROJECT, OTHER = 'projeto + pasta', 'só a pasta', 'só o projeto', 'outro'
UNDECLARED = 'não declarada'
TEST_LIBS = {
    'framework': ('xunit', 'xunit.v3', 'NUnit', 'MSTest', 'MSTest.TestFramework', 'TUnit'),
    'asserção': ('FluentAssertions', 'AwesomeAssertions', 'Shouldly'),
    'dublê': ('Moq', 'NSubstitute', 'FakeItEasy'),
    'integração': ('Testcontainers', 'Microsoft.AspNetCore.Mvc.Testing'),
}


class Project:
    """Pasta lida uma vez: os arquivos, o XML já aberto e o que não deu para ler."""

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.files = list(self._walk())
        self.unread = []
        self._xml = {}

    def _walk(self):
        for base, dirs, files in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith('.')
                             and not (base == self.root and d.lower() == 'docs'))
            for name in sorted(files):
                yield os.path.join(base, name)

    def rel(self, path):
        return os.path.relpath(path, self.root).replace(os.sep, '/')

    def ending(self, *suffixes):
        return [f for f in self.files if f.lower().endswith(suffixes)]

    def xml(self, path):
        if path not in self._xml:
            try:
                self._xml[path] = ET.parse(path).getroot()
            except (ET.ParseError, OSError, ValueError, LookupError):
                self.unread.append(self.rel(path))
                self._xml[path] = ET.Element('Project')
        return self._xml[path]

    def folders_up(self, folder):
        """A pasta e as de cima, até a raiz do repositório."""
        while True:
            yield folder
            parent = os.path.dirname(folder)
            if parent == folder or os.path.exists(os.path.join(folder, '.git')):
                return
            folder = parent

    def above(self, path, name):
        """Arquivos com esse nome da pasta de path até a raiz do repositório, o mais próximo primeiro."""
        for folder in self.folders_up(os.path.dirname(path)):
            found = os.path.join(folder, name)
            if os.path.isfile(found):
                yield found


def elements(root, tag):
    return [e for e in root.iter() if isinstance(e.tag, str) and e.tag.rsplit('}', 1)[-1] == tag]


def attribute(element, name):
    """Valor em atributo ou em elemento filho, as duas formas que o MSBuild aceita."""
    if element.get(name):
        return element.get(name).strip()
    child = elements(element, name)
    return (child[0].text or '').strip() if child else ''


def add(found, value, source):
    sources = found.setdefault(value, [])
    if source not in sources:
        sources.append(source)


def prop(project, csproj, *names):
    """Primeira propriedade declarada, no .csproj ou no Directory.Build.props acima dele."""
    for path in [csproj] + list(project.above(csproj, 'Directory.Build.props')):
        for name in names:
            for element in elements(project.xml(path), name):
                if (element.text or '').strip():
                    return element.text.strip(), path
    return None, csproj


def solution_files(project):
    """As solutions da pasta lida; sem nenhuma, as da pasta acima mais próxima que tenha."""
    inside = project.ending(*SOLUTION_SUFFIXES)
    if inside:
        return inside
    for folder in project.folders_up(project.root):
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        found = [os.path.join(folder, n) for n in names if n.lower().endswith(SOLUTION_SUFFIXES)]
        if found:
            return found
    return []


def solutions(project):
    found = {}
    for path in solution_files(project):
        add(found, os.path.splitext(path)[1].lower(), project.rel(path))
    return found


def frameworks(project, csprojs):
    found = {}
    for csproj in csprojs:
        value, source = prop(project, csproj, 'TargetFramework', 'TargetFrameworks', 'TargetFrameworkVersion')
        add(found, value or UNDECLARED, project.rel(source))
    return found


def owner(path, csprojs):
    """O .csproj da pasta mais próxima acima do arquivo."""
    above = [c for c in csprojs if path.startswith(os.path.dirname(c) + os.sep)]
    return max(above, key=lambda c: len(os.path.dirname(c))) if above else None


def is_test(project, csproj):
    libs = {lib.lower() for lib in TEST_LIBS['framework']} | {'microsoft.net.test.sdk'}
    return any(name.lower() in libs for name, _, _ in references(project, csproj))


def split_fixtures(project):
    """Separa o .csproj que mora dentro de um projeto de teste: é massa de teste, não convenção."""
    everything = project.ending('.csproj')
    tests = [os.path.dirname(c) + os.sep for c in everything if is_test(project, c)]
    fixtures = [c for c in everything
                if any(c.startswith(t) and os.path.dirname(c) + os.sep != t for t in tests)]
    return [c for c in everything if c not in fixtures], fixtures


def namespace_pattern(project, csproj, path, actual):
    """Como o namespace se compõe; caixa diferente entre pasta e namespace não conta."""
    stem = os.path.splitext(os.path.basename(csproj))[0]
    root = (prop(project, csproj, 'RootNamespace')[0] or stem).replace('$(MSBuildProjectName)', stem)
    folder = os.path.relpath(os.path.dirname(path), os.path.dirname(csproj))
    parts = [] if folder == '.' else folder.split(os.sep)
    root, *parts = [re.sub(r'[^\w.]', '_', p).lower() for p in [root] + parts]
    actual = actual.lower()
    if actual == '.'.join([root] + parts):
        return PROJECT_AND_FOLDER
    if parts and actual == '.'.join(parts):
        return ONLY_FOLDER
    return ONLY_PROJECT if actual == root else OTHER


def namespaces(project, csprojs, fixtures):
    forms, folders = {}, {}
    for path in project.ending('.cs'):
        csproj = owner(path, csprojs + fixtures)
        if csproj is None or csproj in fixtures or path.lower().endswith(GENERATED):
            continue
        with io.open(path, encoding='utf-8-sig', errors='replace') as fh:
            text = fh.read()
        match = NAMESPACE.search(text)
        if match is None or '<auto-generated' in text[:500]:
            continue
        add(forms, 'namespace X;' if match.group(2) else 'namespace X { }', project.rel(path))
        add(folders, namespace_pattern(project, csproj, path, match.group(1)), project.rel(path))
    return forms, folders


def layout(project, csprojs, fixtures):
    found = {project.rel(c): [] for c in csprojs}
    for path in project.ending('.cs'):
        csproj = owner(path, csprojs + fixtures)
        if csproj is None or csproj in fixtures:
            continue
        folder = os.path.relpath(os.path.dirname(path), os.path.dirname(csproj))
        short = '/'.join(folder.split(os.sep)[:FOLDER_DEPTH])
        folders = found[project.rel(csproj)]
        if short != '.' and short not in folders:
            folders.append(short)
    return found


def central_version(project, csproj, name):
    for path in project.above(csproj, 'Directory.Packages.props'):
        for element in elements(project.xml(path), 'PackageVersion'):
            if (element.get('Include') or '').lower() == name.lower():
                return attribute(element, 'Version'), path
    return '', None


def references(project, csproj):
    """Pacotes de um projeto: nome, versão, onde a versão está escrita."""
    for path in [csproj] + list(project.above(csproj, 'Directory.Build.props')):
        for element in elements(project.xml(path), 'PackageReference'):
            name = (element.get('Include') or '').strip()
            if not name:
                continue
            version, source = attribute(element, 'VersionOverride') or attribute(element, 'Version'), path
            if not version:
                version, central = central_version(project, csproj, name)
                source = central or path
            yield name, version or UNDECLARED, source
    legacy = os.path.join(os.path.dirname(csproj), 'packages.config')
    if os.path.isfile(legacy):
        for element in elements(project.xml(legacy), 'package'):
            if element.get('id'):
                yield element.get('id'), element.get('version') or UNDECLARED, legacy


def packages(project, csprojs):
    found, spelling = {}, {}
    known = {lib.lower(): (role, lib) for role, libs in TEST_LIBS.items() for lib in libs}
    tests = {}
    for csproj in csprojs:
        for name, version, source in references(project, csproj):
            name = spelling.setdefault(name.lower(), name)
            add(found.setdefault(name, {}), version, project.rel(source))
            role, lib = known.get(name.lower(), (None, None))
            if name.lower().startswith('testcontainers'):
                role, lib = 'integração', 'Testcontainers'
            if role:
                add(tests.setdefault(role, {}), lib, project.rel(csproj))
    return found, tests


def extract(root):
    project = Project(root)
    csprojs, fixtures = split_fixtures(project)
    forms, folders = namespaces(project, csprojs, fixtures)
    found, tests = packages(project, csprojs)
    return {'projetos': [project.rel(c) for c in csprojs], 'solution': solutions(project),
            'dotnet': frameworks(project, csprojs), 'namespace_forma': forms, 'namespace_pasta': folders,
            'pastas': layout(project, csprojs, fixtures), 'teste': tests, 'pacotes': found,
            'fixtures': [project.rel(c) for c in fixtures], 'nao_lidos': sorted(set(project.unread))}


def shorten(items, limit):
    extra = len(items) - limit
    return ', '.join(items[:limit]) + (' e mais %d' % extra if extra > 0 else '')


def describe(label, found, diverges=True):
    """Uma linha por item: valor, quantas origens e a primeira; mais de um valor é divergência."""
    if not found:
        return '%s: nada encontrado' % label
    ranked = sorted(found.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    values = ' | '.join('%s [%d: %s]' % (v, len(s), s[0]) for v, s in ranked)
    return '%s%s: %s' % (label, ' DIVERGE' if diverges and len(found) > 1 else '', values)


def render(data):
    lines = ['convenções praticadas: %d projeto(s) .NET' % len(data['projetos']),
             describe('solution', data['solution']),
             describe('versão do .NET', data['dotnet']),
             describe('namespace, forma', data['namespace_forma']),
             describe('namespace, pasta', data['namespace_pasta'])]
    for role in TEST_LIBS:
        if role == 'framework' or role in data['teste']:
            lines.append(describe('teste, %s' % role, data['teste'].get(role, {}), role != 'integração'))
    lines.append('pastas por projeto:')
    for name, folders in data['pastas'].items():
        lines.append('  %s: %s' % (name, shorten(folders, MAX_SHOWN) or 'só a raiz'))
    lines.append('pacotes:')
    for name in sorted(data['pacotes'], key=str.lower):
        lines.append('  ' + describe(name, data['pacotes'][name]))
    if data['fixtures']:
        lines.append('fora da conta: %d projeto(s) dentro de projeto de teste' % len(data['fixtures']))
    if data['nao_lidos']:
        lines.append('não lidos (XML inválido): %s' % ', '.join(data['nao_lidos']))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='convenções que um projeto .NET já pratica')
    ap.add_argument('pasta', nargs='?', default='.')
    root = ap.parse_args(argv).pasta
    if not os.path.isdir(root):
        print('conventions: pasta não encontrada: %s' % root, file=sys.stderr)
        return 1
    data = extract(root)
    if not data['projetos']:
        print('conventions: nenhum .csproj em %s; sem convenção para seguir, vale a da skill' % root)
        return 0
    print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
