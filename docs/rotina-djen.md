# Rotina diária de intimações do DJEN · Sistema Atitude8

Roda num computador no Brasil (o DJEN recusa consultas de fora do país). Executar em dias úteis, de manhã.

## Dados
- Sistema: artefato do Claude, slug `104ef96d-a1aa-4f06-9fa6-50d46562d87d` (ferramentas db_list / db_write do conector claude-artifacts).
- Script: `scripts/djen_atitude8.py` deste repositório (Python 3, só biblioteca padrão).

## Passos
1. `db_list` (as_file, limit 1000) das coleções `precatorios` e `prazos`.
2. Monte `processos.json`: para cada precatório, `{"precId": <id do documento>, "numeros": [origem, precatorio]}` (só os campos preenchidos).
3. Rode `python3 -I scripts/djen_atitude8.py processos.json DIAS saida.json`.
   - Primeira vez: DIAS = 30. Depois: dias desde a última rodada + 2 (mínimo 4), para cobrir fins de semana e dias sem rodada.
   - Saída 2 = DJEN recusou (403): pare e avise.
4. Para cada comunicação em `saida.json`, pule se já existir em `prazos` um documento com o mesmo `djenId`.
   Para as novas, crie (db_write, op set, sem ifVersion) o documento `prazos/djen-<djenId>-<precId>`:
   ```
   precId, ato: "Intimação DJEN: <tipo> · <documento> (<tribunal>): conferir o ato e o prazo",
   inicio: <data de disponibilização AAAA-MM-DD>, dias: null, contagem: "", fatal: "",
   situacao: "Duvidoso", fonte: "DJEN id <djenId> · consulta automática", djenId,
   obs: "<processo> · <órgão> · <link do inteiro teor> · resumo de até 400 caracteres do texto",
   autor: "rotina-djen", criadoEm: <hoje AAAA-MM-DD>
   ```
   Nunca apague nem altere prazos existentes. Não calcule o prazo fatal: fica para conferência humana (data mais cedo possível).
5. Relate em até 4 linhas: período consultado, processos consultados, intimações novas por precatório e erros (número fora do padrão CNJ, falhas de rede).

## Tarefa agendada (app Claude no computador do escritório)

A rotina precisa rodar no computador do escritório (DESKTOP-EU4OKDR), porque o DJEN recusa a nuvem (HTTP 403, conferido em 14/12/2026).
No app Claude desse computador: Tarefas agendadas › Nova tarefa, pasta de trabalho `ATITUDE8` (com este repositório dentro, em `ATITUDE8\Sistema-`),
frequência **dias úteis às 7h40**, conector **claude-artifacts** ligado, e cole o texto abaixo como instrução:

```
Rotina diária de intimações do DJEN do Sistema Atitude8. Siga docs/rotina-djen.md do repositório Sistema- (pasta ATITUDE8\Sistema-), passos 1 a 5, sem pedir confirmação.
- Antes, rode "git -C Sistema- pull" para usar o script mais recente.
- Banco: artefato 104ef96d-a1aa-4f06-9fa6-50d46562d87d. Números dos processos: campos "origem" e "precatorio" de cada documento de "precatorios".
- DIAS: leia o arquivo rotina-djen-ultima.txt (data da última rodada, AAAA-MM-DD). Se não existir, use 30; senão, dias desde essa data + 2, mínimo 4. Ao terminar sem erro 403, grave a data de hoje nesse arquivo.
- Arquivos de trabalho (processos.json, saida.json) ficam fora do repositório Sistema- e nunca vão ao GitHub.
- Só crie documentos novos em "prazos"; nunca altere nem apague os existentes; não calcule prazo fatal.
- Se o script sair com código 2 (DJEN recusou), pare e avise.
- Termine com o relatório de até 4 linhas do passo 5, em português.
```
