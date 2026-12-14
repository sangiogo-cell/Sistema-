#!/usr/bin/env python3
"""Consulta o DJEN (comunicaapi.pje.jus.br) pelos processos dos precatórios do Sistema Atitude8.

Uso: python3 -I djen_atitude8.py PROCESSOS.json DIAS SAIDA.json
  PROCESSOS.json: lista [{"precId": "p01", "numeros": ["0000010-87.2008.8.10.0138", ...]}, ...]
  DIAS: quantos dias para trás consultar (ex.: 10)
  SAIDA.json: grava {"consultadoEm", "inicio", "fim", "erros": [...], "comunicacoes": [...]}

Só lê a API pública do DJEN e grava o arquivo de saída. Precisa rodar de um computador no Brasil:
o DJEN recusa consultas de fora do país (HTTP 403).
"""
import json, sys, time, re, datetime, urllib.request, urllib.parse, urllib.error

API = 'https://comunicaapi.pje.jus.br/api/v1/comunicacao'

def so_digitos(v):
    return re.sub(r'\D', '', str(v or ''))

def consulta(numero, ini, fim):
    itens, pagina, total = [], 1, None
    while True:
        q = urllib.parse.urlencode({'numeroProcesso': numero, 'dataDisponibilizacaoInicio': ini,
                                    'dataDisponibilizacaoFim': fim, 'itensPorPagina': 100, 'pagina': pagina})
        req = urllib.request.Request(API + '?' + q, headers={'Accept': 'application/json', 'User-Agent': 'consulta-djen'})
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.load(r)
        lote = d.get('items') or []
        total = d.get('count', total)
        itens += lote
        if not lote or (total is not None and len(itens) >= total) or pagina >= 20:
            return itens, total
        pagina += 1
        time.sleep(1)

def main():
    procs = json.load(open(sys.argv[1], encoding='utf-8'))
    dias = int(sys.argv[2])
    hoje = datetime.date.today()
    ini, fim = (hoje - datetime.timedelta(days=dias)).isoformat(), hoje.isoformat()
    out = {'consultadoEm': datetime.datetime.now().isoformat(timespec='seconds'), 'inicio': ini, 'fim': fim,
           'consultas': 0, 'erros': [], 'comunicacoes': []}
    vistos = set()
    for p in procs:
        for n in p.get('numeros', []):
            d = so_digitos(n)
            if len(d) != 20:
                out['erros'].append({'precId': p['precId'], 'numero': n, 'erro': 'número fora do padrão CNJ (20 dígitos)'})
                continue
            try:
                itens, total = consulta(d, ini, fim)
                out['consultas'] += 1
            except urllib.error.HTTPError as e:
                out['erros'].append({'precId': p['precId'], 'numero': n, 'erro': f'HTTP {e.code}'})
                if e.code == 403:
                    out['erros'].append({'erro': 'DJEN recusou (403): rode de um computador no Brasil'})
                    json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    sys.exit(2)
                continue
            except Exception as e:
                out['erros'].append({'precId': p['precId'], 'numero': n, 'erro': str(e)[:200]})
                continue
            for it in itens:
                k = it.get('id') or it.get('hash')
                if (p['precId'], k) in vistos:
                    continue
                vistos.add((p['precId'], k))
                out['comunicacoes'].append({
                    'precId': p['precId'], 'numeroConsultado': n, 'djenId': k,
                    'disponibilizacao': it.get('data_disponibilizacao') or it.get('datadisponibilizacao'),
                    'tribunal': it.get('siglaTribunal'), 'orgao': it.get('nomeOrgao'),
                    'tipo': it.get('tipoComunicacao'), 'documento': it.get('tipoDocumento'),
                    'processo': it.get('numeroprocessocommascara') or it.get('numero_processo'),
                    'link': it.get('link'), 'texto': (it.get('texto') or '')[:6000]})
            time.sleep(1)
    json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'consultas': out['consultas'], 'comunicacoes': len(out['comunicacoes']), 'erros': len(out['erros'])}))

if __name__ == '__main__':
    main()
