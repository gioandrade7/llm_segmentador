# Protocolo da avaliação: baselines e ablações

Fixado em 14/12/2026, **antes** das execuções da avaliação (Fase 1 em diante), para que nenhuma escolha abaixo dependa dos números que elas produzirem. Mudanças posteriores entram como emenda datada no fim, sem apagar o texto original. O plano completo está na nota do Vault `Mestrado/Avaliação/Plano de execução — baselines e ablações.md`, a partir do documento "Baselines e ablações para a avaliação do segmentador" (30/11/2026).

Itens marcados **[a confirmar]** dependem do orientador.

## 1. Modelo e amostragem

- **Modelo:** `gpt-5.6-terra` (OpenAI), no pipeline e nos baselines com LLM (B4, B5, B7). O identificador exato devolvido pela API fica em cada `_execucao.json` (`modelos_devolvidos`).
- **Temperatura:** a padrão da API (1). O modelo **recusa** `temperature=0` (erro 400, testado em 14/12/2026). A nota do orientador pedia temperatura 0; com este modelo não é possível.
- **Fixados em toda chamada:** `seed=42` (de melhor esforço: a API não garante determinismo e não devolve `system_fingerprint`) e `reasoning_effort="medium"`.
- **Consequência:** a variação entre execuções existe e é medida pelas repetições (seção 4). A rodada principal anterior (19/11/2026, `resultados/fecho`) rodou sem `seed`, sem `reasoning_effort` explícito e com o `anchor.py` antigo, então não conta como repetição. Ela e todos os resultados anteriores saíram da árvore em 14/12/2026 e estão no commit `e858ca4`: **só entram nas tabelas as execuções feitas a partir de `avaliacao-v1`**.
- **Datas:** cada execução grava início e fim no `_execucao.json`.

## 2. Métrica

- **Principal:** F1 de **blocos exatos** (início e fim casam com o mesmo nó do gabarito), tolerância 0, no **último ciclo**. O melhor ciclo não é reportado como resultado, porque só se sabe qual é olhando o gabarito. Ele pode aparecer como teto, rotulado como tal.
- **Secundárias:** P/R/F1 de inícios, P/R/F1 de fins e cobertura, todas do `avaliacao.avaliar`.
- **Posições:** todos os métodos são avaliados pelo `pos_inicio`/`pos_fim` gravados em cada bloco (`avaliacao.avaliar --posicoes`), e não pela reancoragem. As páginas usadas na avaliação são as mesmas em que o pipeline roda. As de 14/12/2026 foram regeneradas e conferidas bloco a bloco contra o texto gravado na rodada anterior (registro em `resultados/fecho/LEIAME.md`, no commit `e858ca4`).
- **Agregação:** média simples por documento dentro de cada grupo (seção 3), não ponderada por número de nós.

## 3. Documentos e tabelas

A origem do gabarito decide em que tabela o documento entra. Gabaritos gerados por regras sobre o mesmo texto podem favorecer os baselines por regras (B1, B2, B3, B8).

| Grupo | Documentos | Gabarito |
|---|---|---|
| **A. Conferidos** | 10 leis de 2017, `L13467`, `L13709compilado` (LGPD), `edital-sorteio` | gerado por script e conferido à mão ou contra fonte independente; `edital-sorteio` conferido nó a nó |
| **B. Gerados por script, não conferidos nó a nó** | `estatuto-ufam`, `loman`, `L2928`, `edital-inep-064`, `dou2-2026-12-07` | conferidos por continuidade de numeração e posição do marcador |
| **C. TCU** | 29 normas de `gabarito/tcu_amostra.json` | gerado por regex a partir do HTML (`dataset_tcu.py`), nunca conferido à mão |

- **Tabela principal:** grupo A. A conclusão sobre regras contra LLM se apoia nela.
- **TCU em separado** (nota 4 do orientador), com a ressalva de que o gabarito foi gerado por regex. O número de referência é o da partição `teste` (18 normas). As 11 de `dev` (NORMA-18201, -19646, -20055, -20204, -20542, -20797, -20901, -21260, -21767, -24582, -5421) aparecem à parte. B8 (Fernandes et al.) entra só aqui.
- **[a confirmar]** se o grupo B vai numa tabela própria ou junto com o TCU.
- **DOU:** o `dou2-2026-12-07` fica **fora da repetição 1** (decisão de 14/12/2026): sozinho ele custa cerca de 690 milhões de tokens de entrada por repetição, três quartos do total. **[a confirmar]** com o orientador se entra depois; cada documento roda independente, então ele pode ser rodado à parte com a mesma marca (`--grupos dou2-2026-12-07`).
- **Fora:** `sec-rules` (gabarito ainda é rascunho da pág. 16 em diante; B1, B2 e B8 não se aplicam) **[a confirmar]**; `do1-2026-01-13` e `dou2-2026-12-07-p41-55` (testes do `anchor.py`).
- **Pendência:** as páginas do `edital-inep-064` não estão nesta máquina, e o `pdf_extract.py` atual não as reproduz. Sem elas o edital fica fora.

## 4. Repetições e decisão sobre a variação (nota 2 do orientador)

- O pipeline completo roda **3 vezes** com a configuração principal: janela de 10 páginas, até 5 ciclos, 5 páginas por região na amostra do identificador.
- **Reportar:** média, desvio-padrão e amplitude (mínimo e máximo) do F1 principal por grupo, e a amplitude por documento.
- **Regra, fixada aqui:** a variação é **pequena** se, em cada grupo da seção 3, a amplitude do F1 médio entre as 3 repetições for menor que **0,01** e menor que **metade da menor diferença** entre o pipeline e o baseline mais próximo nesse grupo.
  - Pequena: as demais configurações (ablações e baselines com LLM) rodam uma vez.
  - Grande: as ablações também rodam 3 vezes. **[a confirmar]** se os baselines com LLM (B4, B5, B7) também.
- A A1 (sem auditor) é o ciclo 1 de cada repetição, sem execução extra.

## 5. Custo e tempo (nota 3 do orientador)

- Cada execução grava `{saida}_custo.json`: tokens de entrada (e em cache), de saída e de raciocínio, e latência, por chamada, por etapa (identificador, segmentador, auditor) e por ciclo, mais o tempo total do processo.
- **Custo em US$:** calculado depois, sobre os tokens, com a tabela de preços e a data em que foi consultada.
- **Tempo:** reportar a latência somada das chamadas e o tempo total por documento. O tempo de parede da rodada inteira depende do paralelismo e não é comparável entre métodos.
- Baselines sem LLM: tempo de execução local.

## 6. Procedência

- Todo o código da avaliação parte da marca `avaliacao-v1`. Cada execução grava em `{saida}_execucao.json` o commit, a branch, os arquivos rastreados com alteração não commitada, os parâmetros, a amostragem e as versões do Python e da `openai`.
- Uma execução com alteração não commitada não entra nas tabelas.

## Emendas

1. **17/12/2026 — `dou2-2026-12-07` e `sec-rules` entram nas 3 repetições.** Depois de fechadas as 3 repetições dos 45 documentos, os dois foram rodados nas repetições 1, 2 e 3, em paralelo, a partir das 03:10, com o mesmo commit (`d1c4a35`, marca `avaliacao-v1`) e a mesma configuração; o código não mudou. Ressalvas: o gabarito do `sec-rules` ainda é rascunho da pág. 16 em diante, e as páginas dele não puderam ser conferidas contra uma execução antiga (não há PDF nesta máquina nem resultado antigo no histórico). Os dois são reportados em separado dos grupos A, B e C e, para o DOU, também com o grupo B.
2. **17/12/2026 — âncoras do gabarito do `sec-rules`.** As páginas usadas marcam nota de rodapé como `[3]`, e o gabarito tinha `<sup>3</sup>` em 3 âncoras (linhas 99, 378 e 404); com isso, a avaliação falhava. As 3 âncoras foram reescritas com `[N]`, sem mudar nenhum nó; com elas, os 391 nós são encontrados em ordem no texto, o que também confirma que as páginas são as do gabarito. O `avaliar.py` passou a sair com código 1 quando um gabarito falha (antes saía com 0, e o `rodar_rodada` registrava `exit=0` sem `_avaliacao.json`). As avaliações do `sec-rules` nas 3 repetições foram feitas com o gabarito corrigido; o código que rodou o pipeline continua o da `avaliacao-v1`.
3. **30/12/2026 — Fase 4 começa pela A6, nos 47 documentos, com 3 repetições.** Pela regra da seção 4, a variação é grande nos grupos A (amplitude 0,058) e B (0,112), então as ablações rodam 3 vezes. Elas rodam nos mesmos 47 documentos das repetições da Fase 1 (os 45, mais o `dou2-2026-12-07` e o `sec-rules`), com a mesma configuração (janela de 10, até 5 ciclos, `seed=42`, `reasoning_effort="medium"`), em `resultados/a6/repeticao{1,2,3}/`. A A6 roda sozinha primeiro; as outras ablações esperam os números dela, e a A3 espera o orientador escolher o modelo.
   - **A6 (hierarquia certa):** o identificador não é chamado, e a hierarquia vem do gabarito do documento (`avaliacao/hierarquia_gabarito.py`; `main.py --hierarquia-gabarito`, `rodar_rodada --hierarquia-do-gabarito`). Regras da conversão, fixadas antes de rodar: cada tipo de nó é um nível, menos o `fecho` (definido pelas regras de corte); um tipo aninhado nele mesmo vira um nível por profundidade (`1.` › `4.1.` › `8.3.1.`; `(i)` › `(I)`); a ordem é a de `gabarito._ORDEM`, com os tipos sem posição nela (epígrafe, preâmbulo, título, anexo…) logo antes do capítulo e as famílias de marcador pela profundidade média; cada nível traz até 3 marcadores tirados das âncoras do gabarito (unidade sem marcador, como epígrafe, órgão ou ato, mostra as 4 primeiras palavras). O formato é o que o identificador mais escreve nas 141 respostas da Fase 1: um nível por linha, sem numeração, com o nome e os marcadores entre parênteses (`Artigo (Art. 1º, Art. 4º, Art. 7º)`). O texto da hierarquia fica no `_padrao.json` de cada execução (`"origem": "gabarito"`).
   - **Primeira tentativa descartada:** a versão de 30/12/2026 escrevia `nível N: Nome — «até seis palavras de cada âncora»`, formato que o identificador nunca usou; com ela, a A6 mudaria os níveis e a redação ao mesmo tempo. As 3 repetições foram paradas minutos depois de começar (só a `L13467` tinha terminado, em duas delas, sem que o resultado fosse olhado) e a saída foi apagada; as repetições valem a partir do formato acima, tag `ablacao-a6-v2`.
   - **Código:** as flags novas não mudam o caminho padrão; sem elas, o pipeline é o da `avaliacao-v1`. O código da A6 fica só na branch `ablacao-a6` (commit `aabd757`, tag `ablacao-a6-v2`), fora da `main`; a `main` recebe os resultados (`resultados/a6/`) e esta emenda.
   - **DOU da repetição 3 refeita:** em 30/12/2026 às 16:48, no ciclo 2, a API recusou uma chamada do segmentador (erro 400, *prompt flagged as potentially violating our usage policy*) numa janela de portarias de nomeação da pág. 76, que as repetições 1 e 2 processaram várias vezes sem erro. O pipeline não repete chamadas recusadas e só grava os arquivos no fim, então a execução não deixou resultado nem registro de custo. Ela foi refeita do início às 21:11, com o mesmo commit e a mesma configuração, e terminou em 31/12/2026 às 18:29 com `exit=0`; o `status.txt` da repetição 3 guarda as duas tentativas.
