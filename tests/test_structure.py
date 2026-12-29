"""Suite estrutural do bks-sdd-kit.

Verifica o que um refactor de skill pode quebrar sem que ninguem perceba:
frontmatter integro, referencia citada que existe, referencia que existe sendo
citada, comando documentado que esta no repositorio, e as invariantes de
conteudo que dao identidade ao kit.

Nao verifica comportamento — se a skill ainda decide certo e trabalho das suites
em evals/, que rodam o agente de verdade. Esta aqui responde a outra pergunta:
o arquivo continua integro depois que eu mexi nele.

Uso: python tests/test_structure.py
"""
import ast
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BS = chr(92)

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


def read(*parts):
    with io.open(os.path.join(ROOT, *parts), encoding='utf-8') as fh:
        return fh.read()


def listdir(*parts):
    p = os.path.join(ROOT, *parts)
    return sorted(os.listdir(p)) if os.path.isdir(p) else []


def frontmatter(text):
    m = re.match(r'^---\r?\n(.*?)\r?\n---', text, re.S)
    return m.group(1) if m else None


def field(fm, key):
    m = re.search(r'^%s:\s*(.+?)$' % re.escape(key), fm, re.M)
    return m.group(1).strip() if m else None


def test_manifests():
    print('\nmanifestos do plugin')
    plugin = json.loads(read('.claude-plugin', 'plugin.json'))
    market = json.loads(read('.claude-plugin', 'marketplace.json'))

    for key in ('name', 'version', 'description', 'license'):
        check('plugin.json tem %s' % key, key in plugin)

    check('marketplace.json lista o plugin',
          any(p.get('name') == plugin['name'] for p in market.get('plugins', [])))

    versions = set()
    for p in market.get('plugins', []):
        if p.get('name') == plugin['name']:
            versions.add(p.get('version'))
    check('versao bate entre plugin.json e marketplace.json',
          versions == {plugin['version']},
          'plugin.json=%s marketplace=%s' % (plugin['version'], sorted(versions)))


def test_skills():
    print('\nskills')
    skills = [d for d in listdir('skills')
              if os.path.isdir(os.path.join(ROOT, 'skills', d))]
    check('ha skills no repositorio', bool(skills))

    loose = [f for f in listdir('skills')
             if not os.path.isdir(os.path.join(ROOT, 'skills', f))]
    check('skills/ só contém pastas', not loose,
          'arquivo solto ou pacote .skill: %s' % ', '.join(loose))

    for skill in skills:
        text = read('skills', skill, 'SKILL.md')
        fm = frontmatter(text)
        check('%s: SKILL.md tem frontmatter' % skill, fm is not None)
        if not fm:
            continue

        name = field(fm, 'name')
        check('%s: name bate com o diretorio' % skill, name == skill,
              'frontmatter diz %r' % name)
        check('%s: tem description' % skill, 'description:' in fm)

        if 'description:' in fm:
            desc = fm[fm.index('description:'):]
            check('%s: description tem substancia' % skill, len(desc) > 120,
                  'description com %d chars — curta demais para o agente '
                  'decidir quando usar a skill' % len(desc))

        # recursivo: references/metodo/ guarda os guias dos agentes
        refs_root = os.path.join(ROOT, 'skills', skill, 'references')
        refs_dir = set()
        for dirpath, dirnames, filenames in os.walk(refs_root):
            dirnames[:] = [d for d in dirnames if d != '__pycache__']
            for fn in filenames:
                refs_dir.add(os.path.relpath(os.path.join(dirpath, fn),
                                             refs_root).replace(BS, '/'))

        declared = set(re.findall(
            r'references/((?:[a-z0-9-]+/)*[a-z0-9-]+\.md)', text))
        missing = declared - refs_dir
        check('%s: toda referencia citada com caminho existe' % skill, not missing,
              'citadas e ausentes: %s' % ', '.join(sorted(missing)))

        if refs_dir:
            mentioned = set(r for r in refs_dir if re.search(
                r'(?<![a-z0-9-])' + re.escape(r), text))
            orphans = refs_dir - mentioned
            check('%s: toda referencia e alcancavel pelo SKILL.md' % skill,
                  not orphans,
                  'nunca citadas: %s' % ', '.join(sorted(orphans)))

            bare = (refs_dir & mentioned) - declared
            check('%s: referencia citada com o caminho references/' % skill,
                  not bare,
                  'citadas so pelo nome: %s' % ', '.join(sorted(bare)))


def test_commands():
    print('\ncomandos')
    files = [f for f in listdir('commands') if f.endswith('.md')]
    check('ha comandos no repositorio', bool(files))

    for f in files:
        fm = frontmatter(read('commands', f))
        check('%s: tem frontmatter com description' % f,
              fm is not None and 'description:' in fm)

    readme = read('README.md')
    # o README cita o comando namespaceado (`/bks:save`); ver docs/ARCHITECTURE.md
    documented = set(re.findall(r'\|\s*`/bks:([a-z-]+)`\s*\|', readme))
    present = set(os.path.splitext(f)[0] for f in files)

    check('todo comando documentado existe', documented <= present,
          'no README mas nao no repositorio: %s'
          % ', '.join(sorted(documented - present)))
    check('todo comando esta documentado', present <= documented,
          'no repositorio mas nao no README: %s'
          % ', '.join(sorted(present - documented)))


def test_pointers():
    """Toda referencia a arquivo do repositorio citada em texto existe em disco.

    O regex das outras suites so casa ASCII minusculo, entao um ponteiro
    acentuado passava sem ser visto. Ver docs/ARCHITECTURE.md.
    """
    print('\nponteiros para arquivo')

    # caminho dentro de crase, com ao menos uma barra, terminando em extensao
    # pipeline Node.js externo citado no bks-sdd e nunca versionado aqui;
    # ver ENTREVISTA-unificacao.md, pendencia fora do escopo
    KNOWN_ABSENT = ('agents/INSTALL-AGENTS.md',
                    'agents/USE-AGENTS-STEPBYSTEP.md')
    KIT_DIRS = ('skills/', 'commands/', 'agents/', 'profiles/',
                'hooks/', 'templates/', 'evals/', 'tests/', 'scripts/')
    pattern = re.compile(r'`([^`\s]+/[^`\s]+\.(?:md|py|json|yaml|yml))`')
    scanned = 0
    broken = []

    for sub in ('commands', 'skills', 'agents', 'profiles'):
        base = os.path.join(ROOT, sub)
        if not os.path.isdir(base):
            continue
        for dirpath, _, filenames in os.walk(base):
            # texto de terceiro, copiado como esta; aponta para o repositorio de origem
            if 'third-party' in dirpath.replace(BS, '/').split('/'):
                continue
            for fn in filenames:
                if not fn.endswith('.md'):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, ROOT).replace(BS, '/')
                text = io.open(full, encoding='utf-8').read()
                for raw in pattern.findall(text):
                    # so ponteiros para dentro do kit; caminho do projeto
                    # consumidor (docs/, decisions/, .logs/) nao existe aqui
                    if not raw.startswith(KIT_DIRS):
                        continue
                    if '[' in raw or '{' in raw or '*' in raw or '<' in raw:
                        continue
                    if raw in KNOWN_ABSENT:
                        continue
                    scanned += 1
                    if not os.path.exists(os.path.join(ROOT, raw)):
                        broken.append('%s -> %s' % (rel, raw))

    check('ha ponteiros para verificar', scanned > 0,
          'nenhum caminho entre crases encontrado — regex quebrou?')
    check('todo ponteiro para arquivo do repositorio existe', not broken,
          '; '.join(sorted(set(broken))))


def test_agents():
    print('\nagentes')
    files = [f for f in listdir('agents') if f.endswith('.md')]
    check('ha agentes no repositorio', bool(files))

    for f in files:
        fm = frontmatter(read('agents', f))
        check('%s: tem frontmatter' % f, fm is not None)
        if not fm:
            continue
        check('%s: name bate com o arquivo' % f,
              field(fm, 'name') == os.path.splitext(f)[0])
        for key in ('description', 'model', 'tools'):
            check('%s: declara %s' % (f, key), field(fm, key) is not None)

    readme = read('README.md')
    documented = set(re.findall(
        r'\|\s*`([a-z]+)`\s*\|[^|]*\|\s*(?:Sonnet|Opus|Haiku)\s*\|', readme))
    present = set(os.path.splitext(f)[0] for f in files)
    check('todo agente esta documentado no README', present <= documented,
          'faltando: %s' % ', '.join(sorted(present - documented)))


def test_hooks():
    print('\nhooks')
    cfg = json.loads(read('hooks', 'hooks.json'))
    scripts_dir = set(listdir('hooks', 'scripts'))

    declared = set()
    for event in cfg.get('hooks', {}).values():
        for matcher in event:
            for hook in matcher.get('hooks', []):
                cmd = hook.get('command', '')
                for m in re.findall(r'scripts/([a-z_]+\.py)', cmd):
                    declared.add(m)

    check('hooks.json declara guardas', bool(declared))
    check('todo guarda declarado existe', declared <= scripts_dir,
          'declarados e ausentes: %s' % ', '.join(sorted(declared - scripts_dir)))

    runnable = set(s for s in scripts_dir
                   if s.endswith('.py') and not s.startswith('_'))
    check('todo guarda do diretorio esta declarado', runnable <= declared,
          'nunca declarados: %s' % ', '.join(sorted(runnable - declared)))

    for s in sorted(scripts_dir):
        if not s.endswith('.py'):
            continue
        try:
            ast.parse(read('hooks', 'scripts', s))
            check('%s: compila' % s, True)
        except SyntaxError as exc:
            check('%s: compila' % s, False, str(exc))


def test_invariants():
    print('\ninvariantes de conteudo')

    tests_skill = read('skills', 'bks-tests', 'SKILL.md')
    check('bks-tests proibe FluentAssertions',
          'FluentAssertions' in tests_skill and 'Assert` nativo' in tests_skill)
    check('bks-tests fixa o projeto de testes em tests/',
          'tests/' in tests_skill and 'Nunca dentro de `src/`' in tests_skill)

    dotnet = read('skills', 'bks-dotnet-solutions', 'SKILL.md')
    check('bks-dotnet-solutions cita o padrao TXC', 'TXC' in dotnet)

    sdd = read('skills', 'bks-sdd', 'SKILL.md')
    phases = set(re.findall(r'^\|\s*\*{0,2}(\d(?:\.\d)?)\*{0,2}\s*\|', sdd, re.M))
    expected = set(['0', '1', '2', '3', '4', '5', '6', '7'])
    check('bks-sdd mapeia as fases 0 a 7', expected <= phases,
          'encontradas: %s' % ', '.join(sorted(phases)))

    guard = read('hooks', 'scripts', 'no_dispatcher.py')
    check('o guarda de dispatcher cobre MediatR e IMediator',
          'MediatR' in guard and 'IMediator' in guard)

    maint = ('skills', 'bks-maintainability-review')
    stacks = [f for f in listdir(*(maint + ('stacks',))) if f.endswith('.md')]
    check('bks-maintainability-review tem a stack .NET', 'dotnet.md' in stacks)
    for f in stacks:
        text = read(*(maint + ('stacks', f)))
        check('stack %s declara Detecção, Repertório e Critérios' % f,
              all(s in text for s in ('## Detecção', '## Repertório', '## Critérios')))

    # cofre específico só no critério condicional, para o núcleo valer em qualquer projeto
    neutral = [read(*(maint + ('SKILL.md',)))] + [
        read(*(maint + ('references', f)))
        for f in ('persona-e-premissas.md', 'criterios-comuns.md', 'rubrica.md')]
    check('núcleo da bks-maintainability-review não cita CyberArk',
          not any('CyberArk' in t for t in neutral))

    command = read('commands', 'maintainability.md')
    check('/bks:maintainability grava fora do app/',
          'outputs/maintainability/' in command and 'outputs/references/' in command)
    check('/bks:canonize sugere o /bks:maintainability',
          '/bks:maintainability' in read('commands', 'canonize.md'))

    for name in ('inventory', 'estimate', 'map', 'run start', 'run done', 'run show'):
        check('/bks:maintainability usa app_map.py %s' % name, 'app_map.py %s' % name in command)
    check('/bks:maintainability valida o backlog', 'backlog.py check' in command)
    check('/bks:maintainability aceita --resume', '--resume' in command)
    review = read('commands', 'review.md')
    check('/bks:review tira a rota do app_map.py', 'app_map.py route' in review)
    check('/bks:review monta as ondas do backlog',
          'backlog.py check' in review and 'backlog.py waves' in review)
    check('/bks:loop tem o desfecho não reproduz', 'NÃO REPRODUZ' in read('commands', 'loop.md'))
    skill = read(*maint + ('SKILL.md',))
    check('bks-maintainability-review usa o inventário e o mapa por script',
          'app_map.py inventory' in skill and 'app_map.py map' in skill)
    check('template do parecer cita o backlog',
          '{{ARQUIVO_BACKLOG}}' in read(*maint + ('assets', 'template-parecer.html')))

    for script in ('app_map.py', 'backlog.py'):
        try:
            ast.parse(read('scripts', script))
            parsed = True
        except SyntaxError:
            parsed = False
        check('scripts/%s é Python válido' % script, parsed)
        check('scripts/%s tem teste' % script,
              os.path.isfile(os.path.join(ROOT, 'tests', 'test_' + script)))


def test_profiles():
    print('\nperfis de projeto')
    files = [f for f in listdir('profiles')
             if f.endswith('.md') and f != 'README.md']
    check('ha perfis no repositorio', bool(files))

    schema = json.loads(read('profiles', 'bks-profile.schema.json'))
    declared = set(schema['properties']['profile']['enum'])
    present = set(os.path.splitext(f)[0] for f in files)

    check('todo perfil do schema tem arquivo', declared <= present,
          'no schema mas sem arquivo: %s' % ', '.join(sorted(declared - present)))
    check('todo arquivo de perfil esta no schema', present <= declared,
          'com arquivo mas fora do schema: %s' % ', '.join(sorted(present - declared)))

    readme = read('profiles', 'README.md')
    for name in sorted(present):
        text = read('profiles', '%s.md' % name)
        check('%s: diz o que gera' % name, '## Gera' in text)
        check('%s: declara as fases' % name, '## Fases' in text)
        check('%s: declara os eixos' % name, '## Eixos' in text)
        check('%s: declara as skills' % name, '## Skills' in text)
        check('%s: listado no README de perfis' % name,
              '(%s.md)' % name in readme)


def test_renderers():
    print('\nrenderers de arquitetura')
    files = [f for f in listdir('profiles', 'architecture-renderers')
             if f.endswith('.md') and f not in ('README.md', '_TEMPLATE.md')]
    check('ha renderers no repositorio', bool(files))

    defaults = []
    for f in sorted(files):
        text = read('profiles', 'architecture-renderers', f)
        fm = frontmatter(text)
        name = os.path.splitext(f)[0]
        check('%s: tem frontmatter' % f, fm is not None)
        if not fm:
            continue
        check('%s: renderer bate com o arquivo' % f,
              field(fm, 'renderer') == name)
        check('%s: declara o tipo' % f, field(fm, 'tipo') is not None)
        check('%s: diz quando e a escolha certa' % f,
              '## Quando e a escolha certa' in text)
        check('%s: declara o limite' % f, '## Limite honesto' in text)
        # o frontmatter usa `padrao` ou `padrão`; ver ENTREVISTA-unificacao.md
        if 'true' in (field(fm, 'padrao'), field(fm, 'padrão')):
            defaults.append(name)

    check('ha exatamente um renderer padrao', len(defaults) == 1,
          'padroes encontrados: %s' % (', '.join(defaults) or 'nenhum'))

    schema = json.loads(read('profiles', 'bks-profile.schema.json'))
    schema_default = schema['properties']['axes']['properties'][
        'architecture_renderer'].get('default')
    check('o padrao do schema tem arquivo',
          schema_default in [os.path.splitext(f)[0] for f in files],
          'schema diz %r' % schema_default)


def test_evals():
    print('\nsuites de eval')
    cases = [d for d in listdir('evals')
             if os.path.isfile(os.path.join(ROOT, 'evals', d, 'case.yaml'))]
    check('ha casos de eval', bool(cases))

    plugin = json.loads(read('.claude-plugin', 'plugin.json'))
    declared = plugin.get('experimental', {}).get('evals')
    check('plugin.json aponta o diretorio de evals',
          declared is not None,
          'sem experimental.evals — o comando cai no default evals/')

    try:
        import yaml
    except ImportError:
        print('  nota  pyyaml ausente: os case.yaml nao foram parseados')
        return

    for case in cases:
        try:
            data = yaml.safe_load(read('evals', case, 'case.yaml'))
            ok = True
        except Exception as exc:
            check('%s: case.yaml e YAML valido' % case, False, str(exc))
            continue
        check('%s: case.yaml e YAML valido' % case, ok)

        check('%s: name bate com o diretorio' % case,
              data.get('name') == case,
              'case.yaml diz %r' % data.get('name'))

        # O schema do CLI: `claude plugin eval` recusa a carga fora dele, e o
        # caso nao roda. Ver ARCHITECTURE.md, "Schema dos casos de eval".
        check('%s: schema_version e 1.1' % case,
              data.get('schema_version') == '1.1',
              'diz %r — 1.0 nao carrega mais' % data.get('schema_version'))

        execution = data.get('execution')
        check('%s: tem bloco execution' % case, isinstance(execution, dict),
              'prompt e max_turns vivem dentro de execution no schema 1.1')
        if isinstance(execution, dict):
            check('%s: execution.prompt preenchido' % case,
                  bool(execution.get('prompt')))
            check('%s: execution.max_turns definido' % case,
                  bool(execution.get('max_turns')))

        check('%s: prompt nao ficou no topo' % case, 'prompt' not in data,
              'prompt no topo e schema 1.0 — mover para execution')

        graders = data.get('graders') or []
        check('%s: tem grader' % case, bool(graders))

        vistos = set()
        for i, grader in enumerate(graders):
            nome = grader.get('name')
            check('%s: grader %d tem name' % (case, i), bool(nome),
                  'name e obrigatorio em cada grader')
            check('%s: grader %r nao repete' % (case, nome),
                  nome not in vistos)
            vistos.add(nome)
            check('%s: grader %r sem with_only' % (case, nome),
                  'with_only' not in grader,
                  'with_only saiu do schema — tool_used: Skill ja e indicador')
            if grader.get('type') == 'llm':
                check('%s: grader %r tem criteria' % (case, nome),
                      bool(grader.get('criteria')))

        scoring = [g for g in graders if g.get('type') != 'tool_used']
        check('%s: tem grader que pontua' % case, bool(scoring),
              'so indicadores with-only — o caso nao mede nada')


def test_public_hygiene():
    print('\nhigiene de repositorio publico')
    leaks = {
        'caminho absoluto de maquina':
            re.compile(r'[A-Z]:' + BS + r'{1,2}[A-Za-z]|[A-Z]:/(?:Users|Fabio)'),
        'endereco de e-mail pessoal':
            re.compile(r'[\w.+-]+@(?:gmail|hotmail|outlook)\.com'),
        # caminho do vault do autor; use ${BKS_VAULT}. README e JOURNAL sao
        # isentos: um documenta o valor da variavel, o outro e historico
        'caminho do vault em vez de BKS_VAULT':
            re.compile('[A-Z]:[/' + BS + BS + ']{1,2}2brains'),
        'nome de projeto interno':
            re.compile(r'(?i)nquantic|nq-sec-sdk|layan|dash-scheduller'),
    }
    local = ('JOURNAL.md', 'STATUS.md')
    exempt = {'caminho do vault em vez de BKS_VAULT': ('README.md', 'README.pt-BR.md') + local,
              'nome de projeto interno': local}
    found = dict((k, []) for k in leaks)

    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'results', '__pycache__')]
        for f in files:
            if not f.endswith(('.md', '.json', '.py', '.yaml', '.yml')):
                continue
            path = os.path.join(base, f)
            rel = os.path.relpath(path, ROOT).replace(BS, '/')
            if rel.startswith('tests/'):
                continue
            try:
                with io.open(path, encoding='utf-8') as fh:
                    text = fh.read()
            except Exception:
                continue
            for label, rx in leaks.items():
                if rel in exempt.get(label, ()):
                    continue
                if rx.search(text):
                    found[label].append(rel)

    for label in sorted(leaks):
        hits = found[label]
        check('sem %s' % label, not hits, 'em: %s' % ', '.join(sorted(hits)))


SEVERITY = ('🔴', '⚠️', '🟡', '📌')
ANY_MARK = SEVERITY + ('✅', '❌')
RULE_LINE = re.compile(r'(?i)marca(s)? de severidade|ForbiddenMarkers')
COMMENT = re.compile(r'^\s*(//|#(?!!)|--|/\*|\*)')


def test_severity_marks():
    print('\nmarca de severidade')
    callouts, in_comments = [], []
    for top in ('skills', 'agents', 'commands', 'templates', 'profiles'):
        for base, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [d for d in dirs if d != 'third-party']
            for f in files:
                if not f.endswith('.md'):
                    continue
                path = os.path.join(base, f)
                rel = os.path.relpath(path, ROOT).replace(BS, '/')
                fenced = False
                with io.open(path, encoding='utf-8') as fh:
                    for n, line in enumerate(fh, 1):
                        if line.lstrip().startswith('```'):
                            fenced = not fenced
                            continue
                        if RULE_LINE.search(line):
                            continue
                        if any(m in line for m in SEVERITY):
                            callouts.append('%s:%d' % (rel, n))
                        elif fenced and COMMENT.match(line) and any(m in line for m in ANY_MARK):
                            in_comments.append('%s:%d' % (rel, n))
    check('sem callout de severidade nas instrucoes', not callouts, ', '.join(callouts[:10]))
    check('sem marca em comentario de exemplo de codigo', not in_comments, ', '.join(in_comments[:10]))


def test_canonize_reads_all_input():
    print('\ncanonize lê o docs/input/ inteiro')
    canonize = read('commands', 'canonize.md')
    check('/bks:canonize não restringe o docs/input/ a uma lista de pastas',
          'docs/input/{' not in canonize and 'com todas as subpastas' in canonize)
    cited = set()
    for top in ('commands', 'profiles', 'skills', 'agents', 'templates'):
        for root, _, files in os.walk(os.path.join(ROOT, top)):
            for name in files:
                if name.endswith('.md'):
                    with io.open(os.path.join(root, name), encoding='utf-8') as f:
                        cited |= set(re.findall(r'docs/input/([a-z][a-z0-9-]*)/', f.read()))
    missing = sorted(sub for sub in cited if '`%s/`' % sub not in canonize)
    check('toda subpasta de docs/input/ citada no kit está nomeada no /bks:canonize',
          not missing, 'faltam: %s' % ', '.join(missing))
    check('/bks:canonize lê a pauta de lacunas do --from', 'docs/input/LACUNAS.md' in canonize)
    check('/bks:canonize sem nome do harness', 'bkhar' not in canonize)
    check('/bks:canonize inventaria a pasta do projeto, não a da sessão',
          'scan {projeto}/docs/input' in canonize and 'scan {projeto}/docs/design' in canonize)
    new_project = read('commands', 'new-project.md')
    check('/bks:new-project --from inventaria, confere nomes e copia pelo script',
          all(x in new_project for x in ('context_intake.py scan', 'context_intake.py names',
                                         'context_intake.py copy', 'docs/input/LACUNAS.md')))
    check('/bks:new-project sem nome do harness', 'bkhar' not in new_project)


def test_tests_cover_delivered_code():
    print('\nteste do que é entregue e régua no quality gate')
    pct = re.compile(r'\b\d{2}\s?%\+?\s*(?:de\s+)?(?:cobertura|em linhas|coverage)|cobertura\s+de\s+\d{2}\s?%|/p:Threshold=|<Threshold>', re.I)
    offenders = []
    for top in ('commands', 'skills', 'agents', 'templates', 'profiles'):
        for root, _, files in os.walk(os.path.join(ROOT, top)):
            if 'third-party' in root:
                continue
            for name in files:
                if name.endswith('.md'):
                    path = os.path.join(root, name)
                    try:
                        with io.open(path, encoding='utf-8') as f:
                            text = f.read()
                    except OSError:
                        continue
                    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
                    if pct.search(text):
                        offenders.append(rel + ' (meta de cobertura)')
                    if 'tests/lab/' in text:
                        offenders.append(rel + ' (tests/lab)')
                    if 'class CommentBudgetTests' in text:
                        offenders.append(rel + ' (CommentBudgetTests)')
    check('nenhum guia fixa meta de cobertura, gera tests/lab ou CommentBudgetTests',
          not offenders, '; '.join(offenders))
    sonar = read('skills', 'bks-tests', 'references', 'sonarqube-conformance.md')
    check('o pipeline espera o quality gate e lê a cobertura em OpenCover',
          'sonar.qualitygate.wait=true' in sonar and 'sonar.cs.opencover.reportsPaths' in sonar)
    check('nenhum guia manda gravar o sonar-project.properties numa solution .NET',
          'cat > sonar-project.properties' not in read('skills', 'bks-tests', 'references', 'solution-analysis.md')
          and 'Excluir no `sonar-project.properties`' not in sonar)
    tests_skill = read('skills', 'bks-tests', 'SKILL.md')
    check('a bks-tests sem peça que só o harness tem',
          not any(x in tests_skill for x in ('bkhar', 'recovery.py', 'secret_guard')))
    sdd = read('skills', 'bks-sdd', 'SKILL.md')
    check('a bks-sdd entrega a convenção de comentário ao hook, sem CommentBudgetTests',
          'CommentBudgetTests' not in sdd and '`comment_budget`' in sdd and 'severidade ()' not in sdd)


def test_architecture_tests():
    print('\nteste de arquitetura fixo por stack')
    for stack, target in (('dotnet', 'LayerDependencyTests'), ('go', 'internal/architecture_test.go'),
                          ('typescript', 'tests/architecture.test.ts')):
        skill = 'bks-%s-solutions' % stack
        ref_path = os.path.join(ROOT, 'skills', skill, 'references', 'architecture-tests.md')
        check('%s tem references/architecture-tests.md' % skill, os.path.isfile(ref_path))
        ref = read('skills', skill, 'references', 'architecture-tests.md') if os.path.isfile(ref_path) else ''
        check('%s: a referência sem código de regra nem nome do harness' % skill,
              not re.search(r'\b(?:COD|SEC)-\d{2}\b', ref) and 'bkhar' not in ref.lower())
        check('%s: a referência barra SQL montado com texto' % skill, 'SQL só com parâmetro' in ref
              or 'SQL parametrizado' in ref)
        skill_text = read('skills', skill, 'SKILL.md')
        check('%s exige %s da referência' % (skill, target),
              'architecture-tests.md' in skill_text and target in skill_text)
        check('bks-tests cita %s' % target, target in read('skills', 'bks-tests', 'SKILL.md'))
    check('a prova dos testes de arquitetura existe', os.path.isfile(os.path.join(ROOT, 'tests', 'test_arch_sensors.py')))
    for doc in ('CLAUDE.md', 'README.md', 'README.pt-BR.md'):
        check('%s cita tests/test_arch_sensors.py' % doc, 'test_arch_sensors.py' in read(doc))


def test_author_context():
    print('\nleitura do autor antes de gerar')
    ref_path = os.path.join(ROOT, 'skills', 'bks-standards', 'references', 'antes-de-gerar.md')
    check('bks-standards tem references/antes-de-gerar.md', os.path.isfile(ref_path))
    ref = read('skills', 'bks-standards', 'references', 'antes-de-gerar.md') if os.path.isfile(ref_path) else ''
    for needle in ('bks-premises.md', '${BKS_VAULT}/workbench/profile.md', '${BKS_KNOWLEDGE}/wiki/experiencia/',
                   'não bloqueia'):
        check('antes-de-gerar.md cita %s' % needle, needle in ref)
    check('a bks-standards lista antes-de-gerar.md',
          'references/antes-de-gerar.md' in read('skills', 'bks-standards', 'SKILL.md'))
    for stack in ('dotnet', 'go', 'typescript'):
        text = read('skills', 'bks-%s-solutions' % stack, 'SKILL.md')
        check('bks-%s-solutions lê antes-de-gerar.md antes de gerar' % stack,
              'antes-de-gerar.md' in text and 'bks-standards' in text)
    check('antes-de-gerar.md cita o conventions.py', 'conventions.py' in ref)
    check('a skill .NET traz o comando do conventions.py',
          '${CLAUDE_PLUGIN_ROOT}/scripts/conventions.py' in read('skills', 'bks-dotnet-solutions', 'SKILL.md'))
    check('o conventions.py existe e tem teste',
          all(os.path.isfile(os.path.join(ROOT, *p)) for p in (('scripts', 'conventions.py'),
                                                              ('tests', 'test_conventions.py'))))
    premises = read('skills', 'bks-standards', 'references', 'bks-premises.md')
    check('as premissas apontam a wiki por ${BKS_KNOWLEDGE}, sem caminho relativo',
          '${BKS_KNOWLEDGE}/wiki/' in premises and '../../knowledge' not in premises)
    check('o hook de sessão tem teste', os.path.isfile(os.path.join(ROOT, 'hooks', 'tests', 'test_session_memory.py'))
          and 'test_session_memory.py' in read('hooks', 'tests', 'run.sh'))


def test_single_session_memory():
    print('\nmemória de sessão única na bks-sdd')
    skill = read('skills', 'bks-sdd', 'SKILL.md')
    workspace = read('skills', 'bks-sdd', 'references', 'workspace-structure.md')
    resume = skill.split('### Comando: `--continue`', 1)[1].split('\n### ', 1)[0]
    check('o --continue lê o STATUS.md antes do .states/ antigo',
          0 <= resume.find('STATUS.md') < resume.find('.states/'))
    for name, text in (('SKILL.md', skill), ('workspace-structure.md', workspace)):
        check('%s não grava snapshot' % name, not re.search(r'snapshot|state-(initial|final|\[)', text, re.I))
    tree = skill.split('### Passo 0.3', 1)[1].split('### Passo 0.5', 1)[0]
    check('o workspace novo nasce com STATUS.md e sem .states/', 'STATUS.md' in tree and '.states' not in tree)
    check('o template do STATUS.md é o do kit', 'templates/project-skeleton/STATUS.md' in skill
          and os.path.isfile(os.path.join(ROOT, 'templates', 'project-skeleton', 'STATUS.md')))
    check('cada fase que registra no log atualiza o STATUS.md',
          skill.count('Atualizar o `STATUS.md` (Fase 1.5)') >= 10,
          skill.count('Atualizar o `STATUS.md` (Fase 1.5)'))


def main():
    print('suite estrutural do bks-sdd-kit')
    for fn in (test_manifests, test_skills, test_commands, test_pointers,
               test_agents,
               test_hooks, test_invariants, test_profiles, test_renderers,
               test_evals, test_public_hygiene, test_severity_marks,
               test_canonize_reads_all_input, test_tests_cover_delivered_code, test_architecture_tests,
               test_author_context, test_single_session_memory):
        fn()

    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    if failures:
        print('\nfalharam:')
        for f in failures:
            print('  - %s' % f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
