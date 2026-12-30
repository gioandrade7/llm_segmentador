# Fase 1 da avaliação — 3 repetições do pipeline completo

Execuções que entram nas tabelas da avaliação (`avaliacao/PROTOCOLO.md`, seção 4 e emendas 1 e 2).

## Configuração

- **Código:** commit `d1c4a35` (marca `avaliacao-v1`), sem alterações não commitadas (conferido no `_execucao.json` das 141 execuções).
- **Modelo:** `gpt-5.6-terra` (devolvido pela API em todas as chamadas), `seed=42`, `reasoning_effort="medium"`, temperatura padrão (1): o modelo recusa `temperature=0`.
- **Parâmetros:** `--janela-paginas 10`, `--max-ciclos 5`, `--paginas-amostra 5`.
- **Documentos:** 47 por repetição. Os 45 de `GRUPOS_PADRAO` rodaram com `python -m scripts.rodar_rodada --raiz resultados/repeticaoN`; o `dou2-2026-12-07` e o `sec-rules` rodaram depois, em paralelo nas 3 repetições, com `--documentos` (emenda 1).
- **Avaliação:** `avaliar --posicoes` em todos. O `sec-rules` foi avaliado com o gabarito corrigido da emenda 2.

## Datas (−04:00)

| Repetição | 45 documentos | DOU e `sec-rules` |
|---|---|---|
| 1 | 14/12 23:55 → 15/12 13:59 | 17/12 03:10 → 17/12 21:53 |
| 2 | 15/12 17:58 → 16/12 09:08 | 17/12 03:10 → 17/12 21:22 |
| 3 | 16/12 11:38 → 17/12 00:33 | 17/12 03:10 → 18/12 01:20 |

As 141 execuções terminaram com `exit=0` e 0 JSON inválido.

## F1 de bloco exato, último ciclo

Média simples por documento; desvio-padrão amostral.

| Grupo | Rep. 1 | Rep. 2 | Rep. 3 | Média ± dp | Amplitude | Ciclo 1 (A1) |
|---|---|---|---|---|---|---|
| A conferidos (13) | 0,938 | 0,993 | 0,996 | 0,976 ± 0,033 | 0,058 | 0,918 |
| B script (3) | 0,959 | 0,846 | 0,931 | 0,912 ± 0,059 | 0,112 | 0,852 |
| C TCU teste (18) | 0,969 | 0,969 | 0,975 | 0,971 ± 0,003 | 0,005 | 0,841 |
| C TCU dev (11) | 0,974 | 0,981 | 0,976 | 0,977 ± 0,003 | 0,007 | 0,876 |
| DOU (1) | 0,650 | 0,730 | 0,897 | 0,759 ± 0,126 | 0,248 | 0,740 |
| `sec-rules` (1) | 0,850 | 0,859 | 0,805 | 0,838 ± 0,029 | 0,054 | 0,768 |

## Custo (47 documentos)

| Repetição | Chamadas | Tokens de entrada | Saída | Raciocínio | Latência somada |
|---|---|---|---|---|---|
| 1 | 41.273 | 763,4 M | 10,34 M | 6,22 M | 58,8 h |
| 2 | 41.425 | 774,9 M | 10,30 M | 6,18 M | 62,4 h |
| 3 | 45.286 | 955,4 M | 11,03 M | 6,48 M | 55,1 h |

## Arquivos

`{grupo}/{KEY}/{KEY}*` em cada repetição (formato no `CLAUDE.md`), mais `execucao.json` e `status.txt` da rodada. Os `*.log` (prompts completos e a saída do processo) ficam fora do git pela regra `*.log`.
