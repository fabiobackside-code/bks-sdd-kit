"""Testes do scripts/session_cost.py: acha a sessão certa, soma o uso e grava o ledger.

Monta a pasta de configuração do Claude Code em diretório temporário.

Uso: python tests/test_session_cost.py
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'session_cost.py')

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


class Machine:
    """Pasta pessoal, pasta de configuração e projetos de uma máquina de mentira."""

    def __init__(self):
        self.base = os.path.realpath(tempfile.mkdtemp())
        self.home = os.path.join(self.base, 'home')
        self.config = os.path.join(self.base, 'config')
        os.makedirs(self.home)

    def folder(self, *parts):
        path = os.path.join(self.base, 'work', *parts)
        os.makedirs(path, exist_ok=True)
        return path

    def transcript(self, folder, session, age=0, tokens=100, config=None):
        """Grava um transcript onde o Claude Code o gravaria; age em segundos no passado."""
        slug = re.sub(r'[^A-Za-z0-9]', '-', folder)
        target = os.path.join(config or self.config, 'projects', slug)
        os.makedirs(target, exist_ok=True)
        path = os.path.join(target, session + '.jsonl')
        line = {'timestamp': '2026-12-29T10:00:00Z',
                'message': {'id': 'msg-1', 'model': 'claude-opus-5',
                            'usage': {'input_tokens': tokens, 'output_tokens': 10}}}
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write((json.dumps(line) + '\n') * 2)
        when = os.path.getmtime(path) - age
        os.utime(path, (when, when))

    def usage(self, name, *calls):
        """Projeto com uma sessão; cada chamada é (modelo, uso)."""
        folder = self.folder(name)
        self.transcript(folder, name)
        target = os.path.join(self.config, 'projects', re.sub(r'[^A-Za-z0-9]', '-', folder), name + '.jsonl')
        with io.open(target, 'w', encoding='utf-8') as fh:
            for i, (model, usage) in enumerate(calls):
                fh.write(json.dumps({'message': {'id': 'm%d' % i, 'model': model, 'usage': usage}}) + '\n')
        return folder

    def summary(self, folder):
        return json.loads(self.run(folder, 'session', '--json').stdout)['summary']

    def run(self, cwd, *args, **extra):
        env = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_SESSION_ID')}
        env.update({'HOME': self.home, 'USERPROFILE': self.home, 'CLAUDE_CONFIG_DIR': self.config})
        env.update(extra)
        env = {k: v for k, v in env.items() if v is not None}
        return subprocess.run([sys.executable, SCRIPT] + list(args), cwd=cwd, env=env,
                              capture_output=True, text=True, encoding='utf-8')

    def session(self, cwd, *args, **extra):
        """Id da sessão medida, ou None quando o script não acha nenhuma."""
        r = self.run(cwd, 'session', '--json', *args, **extra)
        return json.loads(r.stdout)['meta']['session_id'] if r.returncode == 0 else None


def test_location(m):
    print('\nonde o transcript está')
    plain = m.folder('loja')
    m.transcript(plain, 'loja-1')
    check('lê a pasta do CLAUDE_CONFIG_DIR', m.session(plain) == 'loja-1')
    m.transcript(plain, 'casa-1', config=os.path.join(m.home, '.claude'))
    check('sem CLAUDE_CONFIG_DIR, lê ~/.claude', m.session(plain, CLAUDE_CONFIG_DIR=None) == 'casa-1')
    check('CLAUDE_CONFIG_DIR vazio vale como ausente', m.session(plain, CLAUDE_CONFIG_DIR='') == 'casa-1')
    odd = m.folder('tmp.Ab_1', 'gestão loja')
    m.transcript(odd, 'odd-1')
    check('ponto, sublinhado, espaço e acento no caminho viram hífen', m.session(odd) == 'odd-1')


def test_right_session(m):
    print('\nqual sessão é medida')
    app = m.folder('app')
    m.transcript(app, 'atual', age=60)
    m.transcript(app, 'outra', age=0)
    check('sem id, vale a mais recente', m.session(app) == 'outra')
    check('a sessão em curso vence a mais recente', m.session(app, CLAUDE_CODE_SESSION_ID='atual') == 'atual')
    check('sessão em curso sem transcript volta para a mais recente',
          m.session(app, CLAUDE_CODE_SESSION_ID='nao-existe') == 'outra')
    check('--session-id vence a sessão em curso',
          m.session(app, '--session-id', 'outra', CLAUDE_CODE_SESSION_ID='atual') == 'outra')
    check('--session-id inexistente não mede outra sessão', m.session(app, '--session-id', 'nao-existe') is None)
    slug = re.sub(r'[^A-Za-z0-9]', '-', m.folder('loja'))
    check('--project vence a sessão em curso',
          m.session(app, '--project', slug, CLAUDE_CODE_SESSION_ID='atual') == 'loja-1')


def test_subfolder(m):
    print('\nsessão aberta em pasta acima')
    vault, repo = m.folder('vault'), m.folder('vault', 'repo')
    m.transcript(repo, 'do-repo', age=60)
    m.transcript(vault, 'do-vault', age=0)
    check('subpasta usa a pasta-mãe mais próxima', m.session(m.folder('vault', 'repo', 'src', 'api')) == 'do-repo')
    neighbor = m.folder('solo')
    m.transcript(neighbor, 'vizinho')
    check('projeto vizinho com o mesmo começo de nome não conta', m.session(m.folder('solo-novo')) is None)


def test_ledger(m):
    print('\nsoma e ledger')
    app = m.folder('conta')
    m.transcript(app, 'c1', tokens=1000)
    data = json.loads(m.run(app, 'session', '--json').stdout)['summary']
    check('linha repetida da mesma mensagem conta uma vez', data['total']['input'] == 1000, data['total'])
    check('custo pela tabela de preços', abs(data['total_cost_usd'] - 0.00525) < 1e-9, data['total_cost_usd'])
    ledger = os.path.join(app, '.logs', 'cost-ledger.jsonl')
    for _ in range(2):
        r = m.run(app, 'append', '--ledger', ledger, '--phase', 'teste')
    check('append sai 0', r.returncode == 0, r.stderr)
    total = json.loads(m.run(app, 'report', '--ledger', ledger, '--json').stdout)
    check('regravar a mesma sessão e fase não soma', total['entries'] == 1
          and total['total']['billable_tokens'] == 1010, total)
    empty = m.run(m.folder('sem-sessao'), 'append', '--ledger', os.path.join(app, 'novo.jsonl'))
    check('sem transcript sai 1, avisa e não cria ledger', empty.returncode == 1 and 'Nenhum transcript' in empty.stderr
          and not os.path.exists(os.path.join(app, 'novo.jsonl')), empty.stderr)


def test_prices(m):
    print('\npreço por modelo')
    million = {'input_tokens': 1000000, 'output_tokens': 1000000, 'cache_read_input_tokens': 1000000,
               'cache_creation': {'ephemeral_5m_input_tokens': 1000000, 'ephemeral_1h_input_tokens': 1000000}}
    for model, usd in (('claude-opus-5-6', 37.2), ('claude-opus-5', 46.75), ('claude-sonnet-5-6', 18.6),
                       ('claude-fable-5-2', 74.2)):
        got = m.summary(m.usage('preco-' + model, (model, million)))
        check('%s pelo preço próprio' % model, abs(got['total_cost_usd'] - usd) < 1e-6, got['total_cost_usd'])
    dated = m.summary(m.usage('datado', ('claude-haiku-4-5-20251001', {'input_tokens': 1000000})))
    check('id com data usa o preço do modelo', dated['total_cost_usd'] == 1.0, dated['total_cost_usd'])

    short, long = {'input_tokens': 100000}, {'input_tokens': 1, 'cache_read_input_tokens': 100000}
    haiku = m.summary(m.usage('haiku', ('claude-haiku-5-5', short), ('claude-haiku-5-5', long)))
    check('Haiku 5.5 cobra pela faixa de cada chamada, cache incluído',
          abs(haiku['total_cost_usd'] - (0.01 + 0.0050005)) < 1e-6 and len(haiku['models']) == 2, haiku)

    print('\nmodelo sem preço')
    folder = m.usage('novo', ('claude-opus-5-9', {'input_tokens': 1000}), ('<synthetic>', {'input_tokens': 0}),
                     ('claude-opus-5-5', {'input_tokens': 1000, 'speed': 'fast'}))
    data = m.summary(folder)
    check('versão nova não herda o preço da antiga, e o modo rápido não sai pelo preço normal',
          data['unknown_models'] == ['claude-opus-5-5 (fast)', 'claude-opus-5-9'], data['unknown_models'])
    check('mensagem sem consumo não vira modelo', '<synthetic>' not in [x['model'] for x in data['models']])
    ledger = os.path.join(folder, 'ledger.jsonl')
    screens = [m.run(folder, 'session').stdout, m.run(folder, 'append', '--ledger', ledger).stdout,
               m.run(folder, 'report', '--ledger', ledger).stdout]
    check('session, append e report avisam que o custo está incompleto',
          all('custo incompleto' in s and 'claude-opus-5-9' in s for s in screens), screens)


def main():
    print('testes do session_cost.py')
    m = Machine()
    try:
        for fn in (test_location, test_right_session, test_subfolder, test_ledger, test_prices):
            fn(m)
    finally:
        shutil.rmtree(m.base, ignore_errors=True)
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
