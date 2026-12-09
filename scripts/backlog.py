#!/usr/bin/env python3
"""Backlog de correção no formato fix-N, sem chamada de modelo: validação e ondas.

Uso:
  backlog.py check ARQUIVO [--repo REPO]             valida os blocos fix-N; com --repo, confere os arquivos citados
  backlog.py waves ARQUIVO [--json] [--only P0,P1] [--ids fix-1,fix-3]
                                                     ondas de correção sem arquivo repetido
"""
import argparse
import io
import json
import os
import re
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')

KEYS = ('resumo', 'severidade', 'eixo', 'arquivos', 'local', 'descricao', 'correcao', 'verificacao')
REQUIRED = ('resumo', 'severidade', 'arquivos', 'local', 'correcao', 'verificacao')
SEVERITIES = ('P0', 'P1', 'P2', 'P3')
WAVE_LIMIT = 4
FENCE_OPEN = re.compile(r'^```(fix-\d+)\s*$')
FENCE_CLOSE = re.compile(r'^```\s*$')
KEY_LINE = re.compile(r'^([a-z]+):\s?(.*)$')


class BacklogError(Exception):
    """Backlog que não se lê: a mensagem diz o que corrigir."""


def parse(text):
    """Devolve (itens, erros); cada item é um dict com id, linha e as chaves do bloco."""
    items, errors = [], []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        item, start, i = {'id': m.group(1), 'linha': i + 1}, i + 1, i + 1
        key = None
        while i < len(lines) and not FENCE_CLOSE.match(lines[i]):
            line = lines[i]
            km = KEY_LINE.match(line)
            if km and not line.startswith((' ', '\t')):
                key, value = km.group(1), km.group(2).strip()
                if key not in KEYS:
                    errors.append('%s (linha %d): chave desconhecida %s' % (item['id'], i + 1, key))
                elif key in item:
                    errors.append('%s (linha %d): chave %s repetida' % (item['id'], i + 1, key))
                item[key] = '' if value == '|' else value
            elif line.strip() and key and line.startswith((' ', '\t')):
                item[key] = (item[key] + '\n' + line.strip()).strip()
            elif line.strip():
                errors.append('%s (linha %d): linha fora de chave' % (item['id'], i + 1))
            i += 1
        if i >= len(lines):
            errors.append('%s (linha %d): bloco sem fechamento' % (item['id'], start))
        items.append(item)
        i += 1
    return items, errors


def files_of(item):
    return [f.strip().replace('\\', '/') for f in item.get('arquivos', '').split(',') if f.strip()]


def validate(items, errors, repo=None):
    errors = list(errors)
    if not items:
        errors.append('nenhum bloco fix-N no arquivo')
    seen = set()
    for it in items:
        if it['id'] in seen:
            errors.append('%s: id repetido' % it['id'])
        seen.add(it['id'])
        for key in REQUIRED:
            if not it.get(key):
                errors.append('%s: falta %s' % (it['id'], key))
        if it.get('severidade') and it['severidade'] not in SEVERITIES:
            errors.append('%s: severidade %s fora de P0–P3' % (it['id'], it['severidade']))
        if repo:
            for f in files_of(it):
                if not os.path.isfile(os.path.join(repo, f)):
                    errors.append('%s: arquivo %s não existe no repositório' % (it['id'], f))
    return errors


def load(path):
    try:
        with io.open(path, encoding='utf-8') as fh:
            return parse(fh.read())
    except OSError as exc:
        raise BacklogError('não li %s: %s' % (path, exc))


def _number(item):
    return int(item['id'].split('-')[1])


def waves(items, only=None, ids=None):
    chosen = [it for it in items
              if (not only or it.get('severidade') in only) and (not ids or it['id'] in ids)]
    chosen.sort(key=lambda it: (SEVERITIES.index(it['severidade']) if it.get('severidade') in SEVERITIES
                                else len(SEVERITIES), _number(it)))
    result = []
    for it in chosen:
        mine = set(files_of(it))
        for wave in result:
            taken = {f for other in wave for f in files_of(other)}
            if len(wave) < WAVE_LIMIT and not (mine & taken):
                wave.append(it)
                break
        else:
            result.append([it])
    return result


def _csv(value):
    return {v.strip() for v in value.split(',') if v.strip()} if value else None


def main(argv=None):
    ap = argparse.ArgumentParser(description='backlog de correção fix-N')
    ap.add_argument('cmd', choices=('check', 'waves'))
    ap.add_argument('file')
    ap.add_argument('--repo')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--only')
    ap.add_argument('--ids')
    args = ap.parse_args(argv)
    try:
        items, parse_errors = load(args.file)
        errors = validate(items, parse_errors, os.path.abspath(args.repo) if args.repo else None)
        if errors:
            for e in errors:
                print('backlog: %s' % e, file=sys.stderr)
            return 1
        if args.cmd == 'check':
            print('%d item(ns) válido(s): %s' % (len(items), ', '.join(it['id'] for it in items)))
            return 0
        result = waves(items, _csv(args.only), _csv(args.ids))
        if args.json:
            print(json.dumps({'ondas': [[{k: it.get(k) for k in ('id', 'severidade', 'resumo')}
                                         | {'arquivos': files_of(it)} for it in w] for w in result]},
                             ensure_ascii=False, indent=1))
        else:
            for n, wave in enumerate(result, 1):
                print('onda %d: %s' % (n, ', '.join('%s (%s)' % (it['id'], it['severidade']) for it in wave)))
            if not result:
                print('nenhum item selecionado')
    except BacklogError as exc:
        print('backlog: %s' % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
