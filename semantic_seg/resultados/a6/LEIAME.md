# Ablação A6 — hierarquia certa, 3 repetições

O pipeline roda sem o identificador, com a hierarquia tirada do gabarito de cada documento (`avaliacao/PROTOCOLO.md`, emenda 3). O resto é igual à Fase 1 (`resultados/LEIAME.md`), e por isso a diferença mede quanto do erro vem da hierarquia.

## Configuração

- **Código:** branch `ablacao-a6`, commit `aabd757` (tag `ablacao-a6-v2`), sem alterações não commitadas (conferido no `_execucao.json` das 141 execuções). Esse código não está na `main`; para rodar de novo, `git checkout ablacao-a6-v2`.
- **Hierarquia:** `avaliacao/hierarquia_gabarito.py` (na branch do código) converte o gabarito no formato do identificador. O texto usado em cada execução está no `_padrao.json` (`"origem": "gabarito"`, `"gabarito": "gabarito/<KEY>.md"`). Nenhuma execução chamou o identificador.
- **Modelo:** `gpt-5.6-terra` (devolvido pela API em todas as chamadas), `seed=42`, `reasoning_effort="medium"`.
- **Parâmetros:** `--janela-paginas 10`, `--max-ciclos 5`, `--paginas-amostra 5` (sem efeito aqui, porque não há amostra para o identificador).
- **Documentos:** os mesmos 47 da Fase 1. Em cada repetição rodou `python -m scripts.rodar_rodada --raiz resultados/a6/repeticaoN --hierarquia-do-gabarito --paralelo 16 --grupos tcu lei_2017 L13467 L13709compilado edital-sorteio estatuto-ufam loman L2928 dou2-2026-12-07 sec-rules`, com as 3 repetições em paralelo.
- **Avaliação:** `avaliar --posicoes` em todos.

## Datas (−04:00)

| Repetição | Início | 46 documentos sem a DOU | DOU |
|---|---|---|---|
| 1 | 30/12 06:30 | 30/12 21:19 | 31/12 04:39 |
| 2 | 30/12 06:30 | 30/12 21:25 | 31/12 08:01 |
| 3 | 30/12 06:30 | 30/12 21:11 | 31/12 18:29 (refeita, ver abaixo) |

As 141 execuções terminaram com `exit=0` e 0 JSON inválido. A primeira tentativa da DOU na repetição 3 caiu às 16:48 de 30/12, com um erro 400 da API (*prompt flagged*), e foi refeita do início às 21:11 com o mesmo commit (emenda 3). O `status.txt` da repetição 3 guarda as duas tentativas. A tentativa que caiu não gravou nenhum arquivo, nem `_custo.json`, então o custo dela (~10 h, até o ciclo 2) não está nas tabelas.

## F1 de bloco exato, último ciclo

Média simples por documento; desvio-padrão amostral. A coluna "Fase 1" tem a média ± dp das 3 repetições do pipeline completo.

| Grupo | Rep. 1 | Rep. 2 | Rep. 3 | Média ± dp | Amplitude | Fase 1 | Δ | Ciclo 1 (A6 / Fase 1) |
|---|---|---|---|---|---|---|---|---|
| A conferidos (13) | 1,000 | 0,998 | 0,999 | 0,999 ± 0,001 | 0,002 | 0,976 ± 0,033 | +0,023 | 0,968 / 0,918 |
| A sem `L13467` (12) | 1,000 | 0,998 | 0,999 | 0,999 ± 0,001 | 0,002 | 0,990 ± 0,006 | +0,009 | |
| B script (3) | 0,974 | 0,956 | 0,965 | 0,965 ± 0,009 | 0,018 | 0,912 ± 0,059 | +0,053 | 0,922 / 0,852 |
| B + DOU (4) | 0,959 | 0,932 | 0,945 | 0,945 ± 0,013 | 0,027 | 0,874 ± 0,053 | +0,071 | |
| C TCU teste (18) | 0,987 | 0,986 | 0,985 | 0,986 ± 0,001 | 0,002 | 0,971 ± 0,003 | +0,015 | 0,900 / 0,841 |
| C TCU dev (11) | 0,986 | 0,983 | 0,987 | 0,986 ± 0,002 | 0,005 | 0,977 ± 0,003 | +0,009 | 0,938 / 0,876 |
| DOU (1) | 0,912 | 0,861 | 0,884 | 0,886 ± 0,026 | 0,051 | 0,759 ± 0,126 | +0,126 | 0,800 / 0,740 |
| `sec-rules` (1) | 0,796 | 0,761 | 0,780 | 0,779 ± 0,017 | 0,035 | 0,838 ± 0,029 | −0,059 | 0,793 / 0,768 |

## Métricas secundárias, último ciclo (média das 3 repetições)

| Grupo | Início P / R / F1 | Fim P / R / F1 | Exato P / R | Cobertura | Cobertura na Fase 1 |
|---|---|---|---|---|---|
| A conferidos | 1,000 / 0,999 / 0,999 | 1,000 / 0,999 / 0,999 | 0,999 / 0,999 | 1,000 | 1,000 |
| B script | 0,999 / 0,963 / 0,980 | 0,995 / 0,959 / 0,977 | 0,983 / 0,948 | 0,973 | 0,987 |
| C TCU teste | 0,997 / 0,990 / 0,993 | 0,996 / 0,990 / 0,993 | 0,989 / 0,982 | 0,997 | 0,999 |
| C TCU dev | 1,000 / 0,986 / 0,993 | 1,000 / 0,986 / 0,993 | 0,993 / 0,979 | 0,998 | 0,997 |
| DOU | 0,953 / 0,939 / 0,946 | 0,947 / 0,933 / 0,940 | 0,892 / 0,879 | 0,981 | 0,812 |
| `sec-rules` | 0,940 / 0,847 / 0,891 | 0,935 / 0,841 / 0,886 | 0,822 / 0,740 | 0,995 | 0,997 |

## O que os números mostram

- Com a hierarquia do gabarito, a variação entre as repetições cai muito nos grupos A e B, que eram os de variação grande na Fase 1 (amplitude de 0,058 para 0,002 em A e de 0,112 para 0,018 em B).
- O ganho em A vem quase todo da `L13467`, que tinha caído para 0,400 numa repetição da Fase 1, e do `edital-sorteio` (0,949 → 1,000). Em B, vem da `L2928` (0,801 → 0,952 na média). Na DOU, o ganho aparece sobretudo na revocação e na cobertura (0,812 → 0,981).
- O auditor aprova quase o mesmo número de documentos: 32 / 28 / 30, contra 28 / 33 / 30 na Fase 1. Mesmo com a hierarquia certa, o TCU fica em ~0,986, então o erro que sobra vem do segmentador e do auditor.
- **`sec-rules` piora (−0,059).** Hipótese, ainda não verificada: no nível de seção, dois dos três exemplos que a conversão tira do gabarito são rubricas e não marcadores, como em `Seção (FINDINGS, SEC. 203A., INVESTMENT ADVISORY CONTRACTS)`, e a epígrafe sai cortada (`INVESTMENT ADVISERS ACT OF`). A hierarquia do identificador na Fase 1 dizia "SEC. 201., SEC. 202., … podendo ter rubrica temática".
- 24 dos 47 documentos têm F1 idêntico nas 3 repetições (22 na Fase 1).

## Custo (47 documentos)

| Repetição | Chamadas | Tokens de entrada | Saída | Raciocínio | Latência somada |
|---|---|---|---|---|---|
| 1 | 43.248 | 913,2 M | 10,65 M | 6,33 M | 59,2 h |
| 2 | 45.293 | 948,4 M | 11,65 M | 7,13 M | 64,2 h |
| 3 | 41.566 | 814,7 M | 10,47 M | 6,34 M | 58,8 h |

Sem o identificador, o custo dos 46 documentos sem a DOU fica praticamente igual ao da Fase 1 nas 3 repetições: 616,6 M tokens de entrada contra 628,4 M. A DOU sozinha responde por ~77% da entrada (média de 686,6 M por execução, contra 621,8 M na Fase 1).

## Arquivos

`{grupo}/{KEY}/{KEY}*` em cada repetição (formato no `CLAUDE.md`), mais `execucao.json` e `status.txt` da rodada. Os `*.log` (prompts completos, saída do processo e o log da tentativa da DOU que caiu, `dou2-2026-12-07.falha1.log`) ficam fora do git pela regra `*.log` e só existem na máquina que rodou.
