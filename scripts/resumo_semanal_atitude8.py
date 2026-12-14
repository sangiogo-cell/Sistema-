#!/usr/bin/env python3
"""Resumo semanal do Sistema Atitude8.

Uso: python3 -I resumo_semanal_atitude8.py BACKUP.json AAAA-MM-DD SAIDA_DIR [DATA_ULTIMA_COPIA]

Lê o JSON gerado por backup_atitude8.py e grava SAIDA_DIR/resumo.html,
SAIDA_DIR/resumo.txt e SAIDA_DIR/resumo.json (contagens). Só lê; não altera nada.
"""
import json, sys, os, html
from datetime import date, timedelta

LINK = 'https://claude.ai/artifact/31oZoLsdkUYYdsaqxs9uNk'


def pd(s):
    try:
        y, m, d = str(s)[:10].split('-')
        return date(int(y), int(m), int(d))
    except Exception:
        return None


def fd(s):
    d = pd(s)
    return d.strftime('%d/%m/%Y') if d else '—'


def brl(v):
    try:
        v = float(v)
    except Exception:
        return '—'
    s = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return 'R$ ' + s


def reg(x):
    r = (x.get('regime') or '').lower()
    return 'Especial' if 'especial' in r else 'Geral' if any(k in r for k in ('geral', 'comum', 'ordin')) else ''


def main():
    src, hoje_s, out = sys.argv[1], sys.argv[2], sys.argv[3]
    ult_copia = sys.argv[4] if len(sys.argv) > 4 else None
    hoje = pd(hoje_s)
    j = json.load(open(src, encoding='utf-8'))
    C = j['colecoes']
    P, A, T, Z, D = (C.get(k, {}) for k in ('precatorios', 'analises', 'tarefas', 'prazos', 'despesas'))
    nome = lambda pid: (lambda p: f"nº {str(p.get('n', '')).zfill(2)} · {p.get('cedente', '')}" if p else '')(P.get(pid))
    dias = lambda s: (pd(s) - hoje).days if pd(s) else None
    sec = []  # (titulo, [linhas texto], nota_vazio)

    # 1. Prazos judiciais abertos
    zab = [(i, z) for i, z in Z.items() if z.get('situacao') in ('Aberto', 'Duvidoso')]
    venc, prox, semd = [], [], []
    for i, z in sorted(zab, key=lambda t: t[1].get('fatal') or '9999'):
        d = dias(z.get('fatal'))
        txt = f"{z.get('ato', '')} ({nome(z.get('precId'))})" if z.get('precId') else z.get('ato', '')
        if d is None:
            semd.append(f"{txt} · sem data fatal · {z.get('situacao')}")
        elif d < 0:
            venc.append(f"VENCIDO em {fd(z.get('fatal'))} · {txt} · {z.get('situacao')}")
        elif d <= 14:
            prox.append(f"{fd(z.get('fatal'))} (em {d} dia{'s' if d != 1 else ''}) · {txt}")
    sec.append(('Prazos judiciais', venc + prox + semd, 'Nenhum prazo aberto vence nas próximas duas semanas.'))

    # 2. Tarefas
    tab = [t for t in T.values() if not t.get('feito')]
    tl = []
    for t in sorted(tab, key=lambda t: (not t.get('urgente'), t.get('prazo') or '9999')):
        d = dias(t.get('prazo'))
        if t.get('urgente') or (d is not None and d <= 7):
            when = '' if d is None else (f' · VENCIDA em {fd(t["prazo"])}' if d < 0 else f' · até {fd(t["prazo"])}')
            tl.append(f"{'URGENTE · ' if t.get('urgente') else ''}{t.get('titulo', '')}{when} · {t.get('resp', '')}"
                      + (f" ({nome(t.get('precId'))})" if t.get('precId') else ''))
    outras = len(tab) - len(tl)
    if outras > 0:
        tl.append(f'Mais {outras} tarefa{"s" if outras > 1 else ""} em aberto sem urgência nem prazo nesta semana.')
    sec.append(('Tarefas', tl, 'Nenhuma tarefa em aberto.'))

    # 3. Novos casos
    nl = []
    ativos = {i: a for i, a in A.items() if (a.get('status') or 'Em análise') in ('Em análise', 'Proposta')}
    for i, a in sorted(A.items(), key=lambda t: str(t[1].get('n', '')).zfill(3)):
        nm = f"Análise {str(a.get('n', '')).zfill(2)} · {a.get('parte', '')}"
        if a.get('status') == 'Arquivado' and a.get('revisarEm') and dias(a['revisarEm']) is not None and dias(a['revisarEm']) <= 7:
            nl.append(f"Revisar: {nm} (marcada para {fd(a['revisarEm'])})")
        if a.get('propStatus') == 'Enviada':
            d = dias(a.get('propEnviada'))
            if d is None or d <= -7:
                nl.append(f"Proposta sem resposta: {nm}, enviada em {fd(a.get('propEnviada'))}"
                          + (f", teto {brl(a.get('propValor'))}" if a.get('propValor') is not None else ''))
        if a.get('propValidade') and a.get('status') == 'Proposta' and dias(a['propValidade']) is not None and 0 <= dias(a['propValidade']) <= 7:
            nl.append(f"Proposta vence em {fd(a['propValidade'])}: {nm}")
    aguard = [a for a in ativos.values() if reg(a) == 'Especial' and not str(a.get('anoPrevEsp') or '').strip().isdigit()]
    for a in aguard:
        nl.append(f"Aguardando previsão de pagamento: análise {str(a.get('n', '')).zfill(2)} · {a.get('parte', '')}"
                  + (f" (aviso ao intermediário gerado em {fd(a['avisoPrevEm'])})" if a.get('avisoPrevEm') else ' (aviso ao intermediário ainda não gerado)'))
    deb = [a for a in ativos.values() if not a.get('debUniaoSt') or not a.get('debMunSt')]
    if deb:
        nl.append(f"Débitos do cedente não checados em {len(deb)} análise{'s' if len(deb) > 1 else ''} em andamento: "
                  + ', '.join(str(a.get('n', '')).zfill(2) for a in sorted(deb, key=lambda a: str(a.get('n', '')).zfill(3))))
    sec.append(('Novos casos', nl, 'Nada pendente nos novos casos.'))

    # 4. Carteira
    cl = []
    aguard_p = [p for p in P.values() if p.get('status') not in ('Pago',)]
    for p in sorted(P.values(), key=lambda p: str(p.get('n', '')).zfill(3)):
        d = dias(p.get('prazo'))
        if d is not None and d <= 14 and p.get('status') != 'Pago':
            cl.append(f"Próximo prazo {fd(p['prazo'])}{' (VENCIDO)' if d < 0 else ''}: nº {str(p.get('n', '')).zfill(2)} · {p.get('cedente', '')}"
                      + (f" · {p.get('prazoDesc')}" if p.get('prazoDesc') else ''))
    res = [p for p in P.values() if (p.get('status') == 'Pago parcial' and p.get('residuo') != 'Sem resíduo: quitado')
           or p.get('residuo') in ('Há resíduo a receber', 'Resíduo em discussão no processo')]
    for p in res:
        cl.append(f"Valor ainda a receber: nº {str(p.get('n', '')).zfill(2)} · {p.get('cedente', '')}"
                  + (f" · {brl(p.get('residuoValor'))}" if p.get('residuoValor') else ''))
    conf = [p for p in P.values() if p.get('status') == 'Pago' and not p.get('residuo')]
    if conf:
        cl.append(f"{len(conf)} precatório{'s' if len(conf) > 1 else ''} pago{'s' if len(conf) > 1 else ''} com resíduo ainda não conferido (filtro \"Pagos com resíduo a conferir\").")
    semfila = [p for p in aguard_p if not p.get('posFila')]
    velha = [p for p in aguard_p if p.get('posFila') and (dias(p.get('posData')) is None or dias(p.get('posData')) < -60)]
    if semfila:
        cl.append(f"Posição na fila nunca consultada em {len(semfila)} de {len(aguard_p)} precatórios a receber.")
    if velha:
        cl.append(f"Posição na fila com mais de 60 dias em {len(velha)} precatórios: "
                  + ', '.join(str(p.get('n', '')).zfill(2) for p in sorted(velha, key=lambda p: str(p.get('n', '')).zfill(3))))
    semcomp = [i for i in C.get('fin', {}) if not (P.get(i, {}).get('comprovantes'))]
    if semcomp:
        cl.append(f"{len(semcomp)} compra{'s' if len(semcomp) > 1 else ''} sem comprovante de pagamento anexado.")
    sec.append(('Carteira', cl, 'Nada pendente na carteira.'))

    # 5. Despesas
    dl = []
    for d0 in sorted(D.values(), key=lambda x: x.get('venc') or '9999'):
        dd = dias(d0.get('venc'))
        if not d0.get('pagoEm') and dd is not None and dd <= 14:
            dl.append(f"{'VENCIDA ' if dd < 0 else ''}{fd(d0['venc'])} · {d0.get('desc', '')} · {brl(d0.get('valor'))}")
    sec.append(('Despesas a pagar', dl, 'Nenhuma despesa vence nas próximas duas semanas.'))

    # 6. Cópia de segurança
    bl = []
    if ult_copia:
        dd = dias(ult_copia)
        bl.append(f"Última cópia de segurança no Drive: {fd(ult_copia)}" + (' (ATENÇÃO: mais de 35 dias)' if dd is not None and dd < -35 else '') + '.')
    else:
        bl.append('ATENÇÃO: nenhuma cópia de segurança encontrada no Drive.')
    sec.append(('Cópia de segurança', bl, ''))

    alertas = sum(1 for s in sec[:5] for l in s[1] if 'VENCID' in l or 'URGENTE' in l)
    titulo = f"Resumo semanal Atitude8, {fd(hoje_s)}"
    # HTML
    h = [f'<div style="font-family:Arial,sans-serif;font-size:14px;color:#1f2a44;max-width:720px">',
         f'<h2 style="margin:0 0 4px">{html.escape(titulo)}</h2>',
         f'<p style="margin:0 0 16px;color:#555">{"<b style=\'color:#c0392b\'>" + str(alertas) + " item(ns) vencido(s) ou urgente(s).</b> " if alertas else ""}Situação do sistema em {fd(hoje_s)}.</p>']
    t = [titulo, '']
    for tit, linhas, vazio in sec:
        h.append(f'<h3 style="border-bottom:2px solid #ff5922;padding-bottom:3px;margin:18px 0 8px">{html.escape(tit)}</h3>')
        t.append(tit.upper())
        if linhas:
            h.append('<ul style="margin:0;padding-left:20px">' + ''.join(
                f'<li style="margin:3px 0">{"<b style=\'color:#c0392b\'>" if ("VENCID" in l or "URGENTE" in l) else ""}{html.escape(l)}{"</b>" if ("VENCID" in l or "URGENTE" in l) else ""}</li>' for l in linhas) + '</ul>')
            t += ['- ' + l for l in linhas]
        else:
            h.append(f'<p style="margin:0;color:#555">{html.escape(vazio)}</p>')
            t.append(vazio)
        t.append('')
    h.append(f'<p style="margin-top:22px"><a href="{LINK}">Abrir o Sistema Atitude8</a></p>'
             '<p style="color:#888;font-size:12px">Resumo automático semanal, gerado só com a leitura do sistema. Nada foi alterado.</p></div>')
    t += ['Abrir o sistema: ' + LINK, '', 'Resumo automático semanal, gerado só com a leitura do sistema. Nada foi alterado.']
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'resumo.html'), 'w', encoding='utf-8').write(''.join(h))
    open(os.path.join(out, 'resumo.txt'), 'w', encoding='utf-8').write('\n'.join(t))
    json.dump({'assunto': titulo + (f' · {alertas} urgente(s)' if alertas else ''),
               'itens': {s[0]: len(s[1]) for s in sec}, 'alertas': alertas},
              open(os.path.join(out, 'resumo.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(open(os.path.join(out, 'resumo.json'), encoding='utf-8').read())


if __name__ == '__main__':
    main()
