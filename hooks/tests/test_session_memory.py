import json, os, shutil, subprocess, sys, tempfile
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
H = os.path.abspath('hooks/scripts/session_memory.py')
LIMIT = 9000


def run(cwd, vault):
    env = dict(os.environ)
    env.pop('BKS_VAULT', None)
    if vault:
        env['BKS_VAULT'] = vault
    r = subprocess.run([sys.executable, H], cwd=cwd, env=env, capture_output=True, timeout=25)
    raw = r.stdout
    if not raw.strip():
        return raw, ''
    return raw, json.loads(raw.decode('utf-8'))['hookSpecificOutput']['additionalContext']


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


tmp = tempfile.mkdtemp()
try:
    vault = os.path.join(tmp, 'vault')
    profile_text = '# Perfil\n\n' + ('Arquitetura com transação e decisão. ' * 150) + '\n\n## Comunicação\n\nfim-do-perfil\n'
    write(os.path.join(vault, 'workbench', 'profile.md'), profile_text)
    project = os.path.join(tmp, 'proj')
    write(os.path.join(project, 'STATUS.md'), '# STATUS\n\n' + ('Situação do projeto em andamento. ' * 600) + '\nfim-do-status\n')
    write(os.path.join(project, 'JOURNAL.md'), '# JOURNAL\n\n## 2026-12-29 · marco\n\nentrada recente\n')
    empty = os.path.join(tmp, 'vazio')
    os.makedirs(empty)

    cases = []
    raw, ctx = run(project, vault)
    cases.append(('saída cabe no contexto (< %d bytes)' % LIMIT, len(raw) < LIMIT, True))
    cases.append(('perfil chega inteiro', 'fim-do-perfil' in ctx, True))
    cases.append(('STATUS cortado aponta o arquivo', 'STATUS.md' in ctx.split('[...truncado')[-1] if '[...truncado' in ctx else False, True))
    cases.append(('entrada do JOURNAL presente', 'entrada recente' in ctx, True))
    cases.append(('acento sai como texto, não como escape', b'\\u00' not in raw, True))

    big = os.path.join(tmp, 'vault2')
    write(os.path.join(big, 'workbench', 'profile.md'), '# Perfil\n\n' + ('x ' * 6000) + 'fim\n')
    raw, ctx = run(project, big)
    cases.append(('perfil grande ainda cabe', len(raw) < LIMIT, True))
    cases.append(('perfil cortado aponta o arquivo', 'profile.md' in ctx.split('[...truncado')[-1] if '[...truncado' in ctx else False, True))

    raw, ctx = run(vault, vault)
    cases.append(('raiz do vault carrega o perfil', 'fim-do-perfil' in ctx, True))
    raw, ctx = run(empty, None)
    cases.append(('sem vault e sem projeto, nada sai', raw.strip() == b'', True))

    fail = 0
    for name, got, exp in cases:
        ok = got == exp
        fail += (not ok)
        print('%-5s %-45s esperado=%-5s obtido=%s' % ('OK' if ok else 'FALHA', name, exp, got))
    print('\nfalhas:', fail)
    sys.exit(1 if fail else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
