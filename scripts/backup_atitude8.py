#!/usr/bin/env python3
"""Cópia de segurança do Sistema Atitude8.

Uso: python3 -I backup_atitude8.py PASTA_SAIDA AAAA-MM-DD colecao=arquivo.txt [colecao=arquivo.txt ...]

Cada arquivo.txt é a saída de db_list (as_file) do claude-artifacts: um objeto JSON
por linha, com id, data, version e updatedAt. Gera:
  Atitude8_backup_AAAA-MM-DD.json  (completo, serve para restaurar)
  Atitude8_backup_AAAA-MM-DD.xlsx  (uma aba por coleção, para leitura)
e imprime um resumo em JSON com a contagem por coleção.
"""
import json, sys, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ORDEM = ['precatorios', 'fin', 'analises', 'tarefas', 'prazos', 'andamentos',
         'despesas', 'tributos', 'parametros']
NOMES = {'precatorios': 'Carteira', 'fin': 'Financeiro', 'analises': 'Novos casos',
         'tarefas': 'Tarefas', 'prazos': 'Prazos', 'andamentos': 'Andamentos',
         'despesas': 'Despesas', 'tributos': 'Tributos', 'parametros': 'Parametros'}


def ler(arq):
    docs = {}
    if not arq or not os.path.exists(arq):
        return docs, {}
    vers = {}
    with open(arq, encoding='utf-8') as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            o = json.loads(ln)
            if 'id' not in o:
                continue
            docs[o['id']] = o.get('data')
            vers[o['id']] = {'version': o.get('version'), 'updatedAt': o.get('updatedAt')}
    return docs, vers


def celula(v):
    if v is None:
        return None
    if isinstance(v, (int, float, str, bool)):
        s = v
    else:
        s = json.dumps(v, ensure_ascii=False)
    if isinstance(s, str) and len(s) > 32000:
        s = s[:32000] + ' [cortado; ver o JSON]'
    return s


def main():
    out, dia, pares = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    arqs = dict(p.split('=', 1) for p in pares)
    cols, meta = {}, {}
    for c in sorted(set(ORDEM) | set(arqs), key=lambda x: (ORDEM.index(x) if x in ORDEM else 99, x)):
        cols[c], meta[c] = ler(arqs.get(c))
    pacote = {'sistema': 'Sistema Atitude8', 'artifact': '104ef96d-a1aa-4f06-9fa6-50d46562d87d',
              'geradoEm': dia, 'contagem': {c: len(d) for c, d in cols.items()},
              'colecoes': cols, 'versoes': meta}
    jn = os.path.join(out, f'Atitude8_backup_{dia}.json')
    with open(jn, 'w', encoding='utf-8') as f:
        json.dump(pacote, f, ensure_ascii=False, indent=1, sort_keys=False)

    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet('Resumo')
    ws.append(['Cópia de segurança do Sistema Atitude8'])
    ws.append(['Data', dia])
    ws.append(['Para restaurar, use o arquivo JSON de mesmo nome.'])
    ws.append([])
    ws.append(['Coleção', 'Documentos'])
    for c, d in cols.items():
        ws.append([NOMES.get(c, c), len(d)])
    ws['A1'].font = Font(bold=True, size=13)
    ws.column_dimensions['A'].width = 28
    hdr = PatternFill('solid', fgColor='1F2A44')
    for c, d in cols.items():
        sh = wb.create_sheet(NOMES.get(c, c)[:31])
        chaves = []
        for v in d.values():
            for k in (v or {}):
                if k not in chaves:
                    chaves.append(k)
        sh.append(['id'] + chaves + ['atualizado em'])
        for cel in sh[1]:
            cel.font = Font(bold=True, color='FFFFFF')
            cel.fill = hdr
        for i in sorted(d):
            v = d[i] or {}
            sh.append([i] + [celula(v.get(k)) for k in chaves] + [meta[c].get(i, {}).get('updatedAt')])
        sh.freeze_panes = 'B2'
        for j in range(1, len(chaves) + 3):
            sh.column_dimensions[get_column_letter(j)].width = 18
    xn = os.path.join(out, f'Atitude8_backup_{dia}.xlsx')
    wb.save(xn)
    print(json.dumps({'json': jn, 'xlsx': xn, 'contagem': pacote['contagem'],
                      'total': sum(pacote['contagem'].values())}, ensure_ascii=False))


if __name__ == '__main__':
    main()
