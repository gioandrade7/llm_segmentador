# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Research pipeline (master's, IComp/UFAM) for semantic segmentation of **structured documents**. Two sequential, independently runnable modules:

```
text_extraction/ → semantic_seg/
```

The segmentation task is **pure segmentation**: find where each semantic block starts and ends. There is no classification and no per-document-type configuration — the prompts are generic and specialize themselves at runtime with the hierarchy of markers inferred from the document (see *The two nested loops*).

A block is a unit's **own** text, cut at **every** marker of any level down to the finest one the document marks: a caput or a title alone, each subdivision separately.

### Documents in the tree

- `sec-rules` — Investment Advisers Act of 1940 (US federal statute, 38 pages; `TITLE II` / `SEC. 203.` / `(a)` / `(1)` / `(A)` / `(i)` / `(I)`). PDF in `text_extraction/data/pdf/sec-rules.pdf`, pages in `text_extraction/out/sec-rules/paginas/`.
- `amostra-sec-rules` — a 15-page excerpt of the same statute (`amostra-sec-rules.pdf`, `out/amostra-sec-rules/paginas/`).
- `L13467` (Lei 13.467/2017, reforma trabalhista) and `L13709compilado` (LGPD, compiled text) — PDFs printed from the browser as 2 pages 14,400 pt tall each; pymupdf4llm glues them into one line, so their pages in `text_extraction/out/<KEY>/paginas/` come from `pdf_extract.py --estrategia texto` (regenerable, git-ignored). Golds `gabarito/L13467.md` (27 nodes; Art. 1º–4º are almost all quoted CLT text) and `gabarito/L13709compilado.md` (483 nodes).
- `tcu` — 29 TCU norms (portarias, resoluções, INs; 1991–2024) sampled from `docs.csv` by `semantic_seg/scripts/dataset_tcu.py`; pages in `text_extraction/out/tcu/<KEY>/` (regenerable, git-ignored), golds in `gabarito/<KEY>.md`, sample manifest in `gabarito/tcu_amostra.json`.

## Setup

```bash
pip install -r requirements.txt
# create .env with OPENAI_API_KEY=sk-...   (there is no .env.example)
```

`OPENAI_API_KEY` is required by `semantic_seg/` only. `text_extraction/` makes no API calls.

## Running Each Module

**Module 1a — PDF → Markdown:**
```bash
cd text_extraction/
python pdf_extract.py -i data/pdf/sec-rules.pdf -o out/sec-rules/paginas
mv out/sec-rules/paginas/documento_final.md out/sec-rules/   # required, see Known Limitations
```
Other flags: `--workers N` (default: half the CPUs), `--chunk-size N` (pages per worker, default auto), `--no-resume` (reprocess pages already written), `--no-final` (skip `documento_final.md`), `--estrategia {auto,markdown,blocos,texto}` (default `auto`: pymupdf4llm if installed, else blocks; `texto` is plain `get_text()`).
Output: `page_NNNN.md` per page (0-indexed, 4 digits) and `documento_final.md`. Resumes automatically.

**Module 1b — RTF → Text:** `python rtf_txt.py` from `text_extraction/`. It walks `data/rtf/<year>/` (1946–2017, 13,029 federal laws named `LEI-<year>-<number>.rtf`, versioned; `2017/` holds the 10 laws behind the `LEI-2017-*.md` golds) with no CLI arguments and writes `out/lei/lei_<year>/lei_NNNN/lei_NNNN.txt`; RTFs are read as `cp1252`.

**TCU sample (gold generation):** `python -m scripts.dataset_tcu` from `semantic_seg/`. It reads `docs.csv` at the repo root (14,469 TCU norms as HTML, 444 MB, git-ignored), filters, draws `--por-estrato` norms (default 5) from each of 6 strata (plana/profunda × pequena 3–8k / média 8–20k / grande 20–50k chars), at least one per stratum with quoted text of another norm when available, and writes pages + gold for each. The first `--dev` (default 2) of each stratum go to the `dev` split, the rest to `teste`; `--semente` (42) fixes the draw. A norm is kept only if `gabarito.py` resolves every anchor exactly at its `<p>`. Rerunning deletes the previous sample's files first and draws again; `--refazer` instead regenerates pages + golds of the norms already in the manifest under the current rules (dropping any the rules now reject), so runs over those pages stay valid. The current manifest came from a 30-norm draw; `NORMA-19967` was dropped by `--refazer` after the quote-closing fix (a bare `(NR)` no longer closes a quotation).

**Module 2 — Semantic Segmentation:**
```bash
cd semantic_seg/
python -m pipeline.main \
    --diretorio ../text_extraction/out/sec-rules/paginas \
    --saida resultados/sec-rules/sec-rules.json \
    --janela-paginas 10 --max-ciclos 10
```

| Flag | Meaning | Default |
|---|---|---|
| `--diretorio` | folder with the paginated `.md` files | required |
| `--extensao` | page file extension | `.md` |
| `--saida` | JSON file for the block list | none (nothing is saved) |
| `--model` | OpenAI model | `gpt-5.6-terra` |
| `--janela-paginas` | pages per context window | `10` |
| `--paginas-amostra` | pages per region (start/middle/end) sent to the identifier | `5` |
| `--max-ciclos` | cap on correction cycles; `0` runs until the auditor approves | `0` |
| `--seed` | sent on every call (best effort: the API promises no determinism) | `42` |
| `--reasoning-effort` | `gpt-5*` only: `minimal`/`low`/`medium`/`high` | `medium` |
| `--hierarquia-gabarito` | ablation A6: skip the identifier and use the hierarchy derived from this gold (`avaliacao/hierarquia_gabarito.py`) | none |

The segmenter prints every full prompt it sends; redirect stdout to a log (`*.log` is git-ignored).

**Batch run:** `python -m scripts.rodar_rodada --raiz resultados/<nome>` (from `semantic_seg/`) runs `pipeline.main` and `avaliacao.avaliar` over the documents of the evaluation minus the DOU (`GRUPOS_PADRAO`: the TCU norms, the 2017 laws with a gold, `L13467`, `L13709compilado`, `edital-sorteio`, `estatuto-ufam`, `loman`, `L2928`; 45 documents), one process per document, largest (in bytes) first. `--grupos` replaces the default groups and `--documentos` picks documents from all of them; `dou2-2026-12-07`, `edital-inep-064` and `sec-rules` run only when asked for. Defaults: `--janela-paginas 10`, `--max-ciclos 5`, `--paginas-amostra 5`, `--paralelo 31`; run it with an interpreter that has `openai` (`../.venv/bin/python` where that venv exists) and under `caffeinate -i -s` on a laptop — when the Mac sleeps, in-flight API calls hang until the client's 600 s timeout; `--simular` only lists the commands; `--hierarquia-do-gabarito` runs ablation A6 (each document gets `--hierarquia-gabarito gabarito/<KEY>.md`). An interrupted run resumes: documents with `_avaliacao.json` are skipped.

A batch run writes each document to `{raiz}/{grupo}/{KEY}/{KEY}` (`grupo` = `tcu`, `lei_2017`, or the document's own KEY), with the process output in `{KEY}.log` and start/end of each document in `{raiz}/status.txt`. A single run writes wherever `--saida` points (the example uses `resultados/<doc>/`); `main.py` creates the folder of `--saida`. It writes `{saida}.json` (final cycle's block list) plus siblings: `{saida}_padrao.json` (the identifier's raw response), `{saida}_cicloN.json` (each cycle's full extraction) and `{saida}_correcao.json` (per cycle: directives applied and the auditor's full response), `{saida}_custo.json` (every LLM call — stage, cycle, input/cached/output/reasoning tokens, latency — with totals per stage and per cycle and the process wall time; no US$, prices are applied later) and `{saida}_execucao.json` (commit, branch, tracked files with uncommitted changes, parameters, sampling, returned model, start/end, Python and `openai` versions). `rodar_rodada` adds `{raiz}/execucao.json` (one entry per start, resumes included), passes `--seed`/`--reasoning-effort` through and scores with `avaliar --posicoes`; it refuses to start when a selected document has no pages. Only `{saida}.json` is protected from overwriting (`_v2`, `_v3` appended); the siblings take the final name and so follow it.

## The two nested loops

This is the core of `semantic_seg/` and the thing to understand before changing anything there.

**Before both — the identifier** (`identificador.py`), one LLM call per run. It reads a sample of **source pages** — `n` contiguous pages each from the start, middle and end (`amostrar_paginas`) — never blocks, and returns **only the hierarchy of markers**:

```json
{"hierarquia": "nível 1: Seção — SEC. 203.\nnível 2: Subseção — (a)\nnível 3: Parágrafo — (1)"}
```

`main.py` passes that string, unchanged, to both the segmenter and the auditor. It comes from the source text so the auditor judges against a spec that doesn't depend on the blocks it is judging.

**Cutting rules live in code, not in the identifier's answer.** `utils_llm.REGRAS_DE_CORTE` (cut at every marker; a unit with subdivisions keeps only the text before the first one; markers outside the hierarchy with the same function also cut; each bibliography entry is a unit; page/column/figure breaks don't end a unit; the **fecho** — place/date, closing formulas and signatures after the last unit — is one block to the end of the document, and there is none when that text is absent) and its exceptions (figure/table captions and table content; **inline lists** whose markers are *not* in the hierarchy, including bold-term items `- **Term** …`, while a bold heading opening a paragraph without a list marker is a unit; text quoted from another statute; cross-references; page noise). `secao_estrutura(padrao)` renders hierarchy + rules and is injected into **both** prompts, so the auditor judges against exactly what the segmenter received. Without a hierarchy, `ESTRUTURA_RESERVA` stands in.

**Outer loop — iterative correction** (`corretor.py:segmentar_com_correcao`): segment the whole document, have an LLM *auditor* judge the result, feed its directives (`insights`) back into the segmentation prompt, repeat. The auditor sees the directives that produced the blocks it judges and returns the **complete** set for the next cycle (keep those that worked, refine or replace the rest), which replaces the previous one. There is no cap on how many: a correction survives only as long as the auditor keeps it. Stops when the auditor approves (`consistente: true`), when it produces no directives, or at `--max-ciclos`. No stagnation detection: with `--max-ciclos 0` a run that is never approved never stops.

**Inner loop — sliding window** (`utils_llm.py:processar_documento_completo`): the whole document is one string with `<!-- PÁGINA N -->` markers; each LLM call is asked for **only the first block** of the current window — the one opened by the first marker in it. The answer is `titulo`, `offset_inicio`, `offset_fim` (literal ~80-char anchors), `pagina_inicio`, `pagina_fim`. A char pointer advances past `offset_fim` (fallbacks: past `offset_inicio`, then to the page after `pagina_fim`). Each block records `pos_inicio`/`pos_fim`, its char span in the full text (`None` when an anchor wasn't found), which the auditor uses to mark the cuts. Nothing checks that a block starts where the pointer was, so a block that opens on a later unit leaves the text in between out of every block. If `pagina_fim` is the window's last page the block may be truncated, so the window doubles **once** and the call is retried. The prompt tells the model, when the window ends before the next marker, to return the block anyway with `pagina_fim` on the last page — that is what triggers the doubling. Invalid JSON is retried up to 3 times.

Prompt precedence, as stated in the prompts: hierarchy + cutting rules are the spec; `insights` are corrections from observed failures and win any conflict.

## Architecture

### text_extraction/
- `pdf_extract.py`: Reads the native text layer — no OCR, no ML, no API calls. Strategy chosen at import time: (1) **pymupdf4llm** (preferred, column/table detection → Markdown), (2) **PyMuPDF blocks + column sort**, (3) plain `get_text()`. Parallel via `ProcessPoolExecutor`. Warns on pages under `MIN_PAGE_CHARS` (100) — likely scanned. Usable as a library: `from text_extraction.pdf_extract import extract_pdf`.
- `rtf_txt.py`: Converts legacy RTF to plain text via `striprtf`.

### semantic_seg/
Code in four packages, every module run as `python -m <package>.<module>` **from `semantic_seg/`** (imports are absolute, `from pipeline.anchor import …`, and paths like `gabarito/` and `../text_extraction/` are relative to it; `python pipeline/main.py` fails on imports):

| Folder | Modules |
|---|---|
| `pipeline/` | `main`, `identificador`, `utils_llm`, `corretor`, `anchor`, `utils_files` |
| `avaliacao/` | `gabarito`, `avaliar`, `hierarquia_gabarito`, `diagnostico_erros`, `grafico_metricas`, `grafico_estratos` |
| `scripts/` | `dataset_tcu`, `rodar_rodada` |
| `baselines/` | empty for now: one module per baseline of the evaluation (see its `__init__.py`) |

Data stays beside them: `gabarito/` (golds) and `resultados/`, where each run of the evaluation gets its own folder (`resultados/repeticao1/` … `repeticao3/`; see *Results in the tree*).

- `main.py`: CLI. Loads pages, runs the identifier (always — no flag to skip it), takes `padrao_dict["hierarquia"]` as the hierarchy text, runs `segmentar_com_correcao`, persists results. It never stops early for lack of a pattern (that check is commented out).
- `identificador.py`: sampling + identifier prompt. The prompt asks for the levels outermost → innermost down to the finest marked, each with an example **exactly as it appears** (Markdown included); unnumbered `#`/`##` headings count as levels; in normative texts incisos/alíneas/numbered items are levels, in non-normative texts inline lists are not; lists what is *not* a marker. Asks for the hierarchy only — no instructions, rules or comments. The sample's provenance (`paginas_amostradas`, `total_paginas`) is commented out, so `_padrao.json` doesn't record which pages were read.
- `utils_llm.py`: `REGRAS_DE_CORTE`, `ESTRUTURA_RESERVA`, `secao_estrutura()`, `construir_prompt()` (segmenter), the sliding-window pipeline, and `completar_json()` — the single LLM entry point (JSON response format; sends `parametros_amostragem(model)`: on `gpt-5*` `seed` + `reasoning_effort`, because these models **refuse `temperature=0`** (400, only the default 1; tested 14/12/2026), elsewhere `seed` + `temperature=0`; logs every call to `registro.py` under its `etapa`; returns the **raw string** when the JSON doesn't parse). Runs before 14/12/2026 (the `fecho` run included) sent no seed and no reasoning effort.
- `corretor.py`: the auditor. `marcar_cortes()` sends the **full text** of the document with the cycle's segmentation marked from each block's `pos_inicio`/`pos_fim`: a `───── corte ─────` line at each block start, `⟪SEM BLOCO⟫…⟪/SEM BLOCO⟫` around text no block covers (whitespace and page markers excepted) and `⟪SOBREPOSIÇÃO⟫…` around text in more than one block; blocks without a span go in a separate list with their raw anchors. The text costs one document per cycle, ~1–2% of what the windows resend. The prompt lists the pathologies to check (engulfing block, text without a block, overlap, broken sequence, improper cut), an explicit approval criterion, an extraction-error clause (never ask the segmenter to reorder text), and how to write directives (imperative Portuguese, identify units by marker + page, never by the markings, never merge siblings, keep directives that worked, most far-reaching first, no cap on count). Response: `problemas`, `erro_extracao`, `consistente`, `insights`. Only `consistente` and `insights` drive the loop; the rest is recorded in `_correcao.json`.
- `anchor.py`: tolerant anchor matching in **five layers** — exact; exact on the first 80 chars; normalized (HTML tags and page markers removed, Markdown stripped, whitespace collapsed, accents decomposed, lowercased, with a position map back to the original); normalized truncated; and, for `offset_fim` only (`preferir_sufixo`), the last 40 chars — because the model cuts an anchor mid-word and reconstructs its *beginning* wrongly while copying the end correctly. The full text is normalized once per run via an identity cache.
- `registro.py`: per-process record of every LLM call and of the run's provenance (`resumo_custo`, `resumo_execucao`, `procedencia`); `corretor.py` tells it the current cycle.
- `utils_files.py`: loads paginated `.md` files sorted by filename (numbered 1..N); assembles the full text; re-injects the page marker when a window starts mid-page.
- `hierarquia_gabarito.py`: ablation A6 — turns a gold into the identifier's format (one level per line, outermost → innermost): every node type but `fecho` is a level, a type nested in itself gets one level per depth (`1.` › `4.1.`), order from `gabarito._ORDEM` (unranked types such as epígrafe/título/anexo just before capítulo; marker families by mean depth), up to 3 markers per level taken from the gold anchors (first 4 words for unmarked units), written as the identifier mostly writes: `Artigo (Art. 1º, Art. 4º, Art. 7º)`, one level per line, no numbering. Rules fixed in `PROTOCOLO.md` amendment 3. `python -m avaliacao.hierarquia_gabarito gabarito/X.md` prints it.
- `gabarito.py` / `avaliar.py`: read an indented-outline gold (`gabarito/<doc>.md`, format in `gabarito.py`'s docstring) and score each `{prefixo}_cicloN.json` against it (`python -m avaliacao.avaliar resultados/repeticao1/tcu/NORMA-18201/NORMA-18201 --posicoes`). Per cycle: P/R/F1 of block **starts**, of block **ends** (an end is right anywhere between the node's end and the next node's start), of **exact blocks**, and **coverage**; `--tolerancia k` in normalized chars. By default a block's span is re-found from its anchors (`spans_previstos`, re-walking the pipeline's pointer); `--posicoes` takes the recorded `pos_inicio`/`pos_fim` instead (`spans_gravados`), valid only on the pages the run was made on — the mode baselines and the evaluation use (`avaliacao/PROTOCOLO.md`). Writes `{prefixo}_avaliacao{--sufixo}.json` and `.png`; the plot shows P/R/F1 of **exact blocks** per cycle. Golds in `gabarito/`: `amostra-sec-rules.md`, `sec-rules.md`, `edital-inep-064.md`, ten `LEI-2017-*.md`, `L13467.md`, `L13709compilado.md`, `edital-sorteio.md`, `estatuto-ufam.md`, `loman.md`, `L2928.md`, `dou2-2026-12-07.md` (DOU Seção 2 of 07/12/2026, 3,702 nodes, script-generated; adds the types `órgão`/`unidade`/`ato`), and the 29 TCU norms (`NORMA-*.md`).

## Results in the tree

**Phase 1 of the evaluation is in the tree:** `semantic_seg/resultados/repeticao1/`, `repeticao2/`, `repeticao3/` — the full pipeline run 3 times (14–18/12/2026) over 47 documents (the 45 of `GRUPOS_PADRAO` plus `dou2-2026-12-07` and `sec-rules`, amendment 1 of `PROTOCOLO.md`), commit `d1c4a35` (tag `avaliacao-v1`) with no uncommitted changes, `gpt-5.6-terra`, `seed=42`, `reasoning_effort=medium`, window 10, ≤5 cycles, 5 sample pages per region. Every document has all the `{saida}*` files plus `_avaliacao.json` (`--posicoes`); the `*.log` files (full prompts) are git-ignored and stay only on the machine that ran them. Run log, configuration and the headline table in `resultados/LEIAME.md`. Exact-block F1, last cycle, mean of the 3 repetitions: group A 0.976 ± 0.033, B 0.912 ± 0.059, TCU teste 0.971 ± 0.003, DOU 0.759, `sec-rules` 0.838; by the protocol's rule the variation is large in A and B, so the ablations run 3 times.

On 14/12/2026 every earlier result was removed, because the evaluation counts only the runs made from tag `avaliacao-v1` on (sampling and `anchor.py` changed, so older runs are not comparable; `semantic_seg/avaliacao/PROTOCOLO.md`). The last commit that has them is `e858ca4`: `semantic_seg/resultados/fecho/` (the previous main experiment, 19/11/2026, `rodar_rodada` over 43 documents plus `edital-sorteio`, `estatuto-ufam`, `loman`, `L2928` and `dou2-2026-12-07` run one by one; window 10, ≤5 cycles, `gpt-5.6-terra` with no seed and the default reasoning effort; details and the per-collection table in its `LEIAME.md`) and `semantic_seg/resultados/anchor/` (`do1-2026-01-13` and `dou2-2026-12-07` with the nearest-occurrence `anchor.py`). Headline numbers of `fecho`, last cycle, exact-block F1: TCU 0.964 (best cycle 0.985), the 10 laws of 2017 and `L13467` 1.000, edital 0.997, LGPD 0.990, `sec-rules` 0.825; almost every node lost was an engulfed enumeration, and `NORMA-5421` (0.664) lost 81 nodes to an anchor matched ~11k chars ahead. At `e858ca4` every run was also re-scored by recorded positions (`*_avaliacao_pos.json`) on regenerated pages checked block by block: means unchanged to three decimals except the DOU's cycle 4 (0.284 → 0.726). Get them back with `git archive e858ca4 semantic_seg/resultados | tar -x`.

Older runs, deleted earlier: at `7325e94` (deleted 03/12/2026) — `resultados_amostra5/` (16/11/2026, the previous main experiment: the 41 documents without `L13467`/`L13709compilado`, same parameters without the fecho rule; TCU F1 0.954, coverage 0.998; against the 2-page sample it fixed the three levels that sample missed — `NORMA-6140` items, `NORMA-6257`/`-21767` alíneas — and dropped some invented ones, but invented others: considerandos in `NORMA-19297`, section rubric as its own level in `sec-rules`); at `73a7100` (deleted 17/11/2026) — `resultados_rodada_sem_limite/` (same code, 2-page sample; TCU F1 0.946, the run of the Vault note `Mestrado/Avaliação/Avaliação da segmentação.md`), `resultados_texto_marcado_sem_limite/` (8 documents rerun with that code: a single norm's F1 swings by up to 0.17 between runs, e.g. `NORMA-20182` 0.845 vs 0.989) and `resultados_5ciclos/` (old auditor before `marcar_cortes`, directives capped at 5); at `5b70291` — the October per-document runs (`resultados/`).

## Known Limitations

- **The TCU golds are generated, not hand-checked.** `dataset_tcu.py` relies on each dispositivo being its own `<p>` in the HTML and drops every norm where that fails (tables, `<li>` lists, struck or compiled text, annexes, glued or malformed markers, signatures followed by more dispositivos, quotes that never close). What it keeps is only as right as its regexes; the 30 norms are clean prose without tables, so they don't exercise the extraction-noise cases.
- **Approval by the auditor is not correctness.** It sees the document but judges it against the same hierarchy and rules the segmenter got, so a segmentation that faithfully follows a wrong hierarchy is a fixed point. It sees only the previous cycle's directives, not earlier blocks, so it can't tell a regression from a defect that was always there. The prompt asks it not to approve a defect it flagged in an earlier cycle; nothing enforces it.
- **The identifier is a single point of failure.** Its hierarchy is the criterion for both segmenter and auditor, so a wrong hierarchy is enforced faithfully. There is no flag to bypass it and no record of the sampled pages.
- **Blocks larger than the window.** The window doubles only once. A block still longer than twice the window comes out truncated, and the pointer resumes mid-unit. If the model returns `offset_inicio: null` instead, the pipeline advances one page and the block is lost. In `sec-rules`, `SEC. 203` alone spans ~12.5 pages: set `--janela-paginas` above the largest expected block.
- **The auditor's JSON is not retried.** If `completar_json` returns a raw string, `segmentar_com_correcao` calls `.get` on it and the run crashes. Only the segmenter retries.
- **`erro_extracao` and `problemas` are not read by code.** An extraction error (e.g. `pymupdf4llm` linearizing columns out of order) can still make the loop oscillate until `--max-ciclos`. `--estrategia blocos` orders such pages differently.
- **`pdf_extract.py` writes `documento_final.md` next to the pages**, and `carregar_paginas` loads every `.md` sorted by filename — `documento_final.md` sorts before `page_0000.md` and would enter as page 1 holding the whole document again. Always move it one level up.
- `pdf_extract.py` requires a native text layer; scanned PDFs need OCR.
