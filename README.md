# Sistema Atitude8 · Carteira de Precatórios

Sistema de gestão da carteira de precatórios da Atitude8 Soluções em Créditos Judiciais.

O sistema roda como artefato do Claude (claude.ai): os dados ficam no banco de dados do próprio artefato, com acesso por perfil (Administrador, Jurídico e Somente leitura). Este repositório guarda **apenas o código**. Nenhum dado de cedente, comprovante ou cópia de segurança entra aqui.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `sistema/index.html` | O sistema inteiro: painel, carteira, novos casos, prazos e tarefas, jurídico, financeiro (custo total, impostos do lucro presumido) e acesso |
| `sistema/lib/` | Leitor de PDF (pdf.js) e índices oficiais de correção (`indices.js`) |
| `sistema/img/` | Logotipo e ícone |
| `scripts/backup_atitude8.py` | Gera a cópia de segurança mensal (JSON completo e planilha XLSX) a partir das coleções do banco |
| `scripts/djen_atitude8.py` | Consulta o DJEN pelos processos de cada precatório e grava as comunicações novas (roda de um computador no Brasil) |
| `scripts/resumo_semanal_atitude8.py` | Monta o resumo semanal enviado por e-mail (prazos, tarefas, novos casos, carteira, despesas) |

## Uso dos scripts

```
python3 -I scripts/backup_atitude8.py PASTA_SAIDA AAAA-MM-DD colecao=arquivo.txt ...
python3 -I scripts/resumo_semanal_atitude8.py BACKUP.json AAAA-MM-DD PASTA_SAIDA [DATA_ULTIMA_COPIA]
```

## Regras do sistema

- O perfil Jurídico inclui e edita, mas não apaga nada.
- Intermediação, resultado, impostos e boletos só o Administrador vê (bloqueio no banco de dados).
- Impostos do lucro presumido são estimativa, para conferir com a contabilidade.
