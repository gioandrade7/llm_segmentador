# resultados_fecho — 48 documentos, com a regra do fecho

> Esta pasta se chamava `semantic_seg/resultados_fecho/` até 14/12/2026, quando passou a `semantic_seg/resultados/fecho/`. Os comandos abaixo e os `.log` registram o nome e o caminho da época; os campos `arquivo_blocos` e `prefixo` dos `.json` foram atualizados para o caminho novo.

Rodada de `rodar_rodada.py` sobre os 43 documentos com gabarito: 29 normas do TCU, 10 leis de 2017, o edital Inep 64/2026, a sec-rules, a Lei 13.467/2017 (`L13467`) e a LGPD compilada (`L13709compilado`). As `REGRAS_DE_CORTE` incluem a regra do fecho: local e data, fórmulas de encerramento e assinaturas formam um único bloco, até o fim do documento.

- **Data:** 19/11/2026, em três partes:
  - as leis de 2017, das 13:43 às 13:50;
  - 5 normas do TCU e a sec-rules, das 13:53 às 20:10, com `--paralelo 6`;
  - o resto, das 21:21 às 23:46, com `--paralelo 31`.
  Os 43 documentos terminaram sem erro (`status.txt`).
- **Comando:** `PYTHONUNBUFFERED=1 caffeinate -i -s ../.venv/bin/python rodar_rodada.py --raiz resultados_fecho --paginas-amostra 5`, com `--grupos`/`--documentos` em cada parte.
- **Parâmetros:** janela de 10 páginas, no máximo 5 ciclos, modelo `gpt-5.6-terra`, 5 páginas por região na amostra do identificador.
- **Interrupção:** entre 16:02 e 20:01 o Mac dormiu, com a tampa fechada na bateria. A sec-rules ficou parada no ciclo 5 e continuou sozinha depois que o Mac acordou.

| Coleção | Docs | Aprovados | F1 exato (último ciclo) | F1 exato (melhor ciclo) | Cobertura |
|---|---|---|---|---|---|
| tcu | 29 | 20 | 0,964 | 0,985 | 0,999 |
| lei_2017 | 10 | 10 | 1,000 | 1,000 | 1,000 |
| edital-inep-064 | 1 | 0 | 0,997 | 0,997 | 1,000 |
| sec-rules | 1 | 0 | 0,825 | 0,838 | 0,981 |
| L13467 | 1 | 1 | 1,000 | 1,000 | 1,000 |
| L13709compilado | 1 | 0 | 0,990 | 0,990 | 0,996 |
| edital-sorteio | 1 | 1 | 1,000 | 1,000 | 1,000 |
| estatuto-ufam | 1 | 0 | 0,970 | 0,986 | 0,987 |
| loman | 1 | 0 | 0,945 | 0,955 | 0,995 |
| L2928 | 1 | 0 | 0,919 | 0,943 | 0,993 |
| dou2-2026-12-07 | 1 | 0 | 0,650 | 0,702 | 0,971 |

Valores médios por coleção, calculados a partir dos `*_avaliacao.json`. As cinco últimas linhas são os documentos acrescentados depois (seção abaixo).

## Documentos acrescentados depois da rodada

Documentos rodados um a um com `main.py`, fora do `rodar_rodada.py`. Os quatro primeiros foram movidos para cá em 07/12/2026 (estavam em `semantic_seg/resultados/<KEY>/`). O código do pipeline é o mesmo da rodada (nenhum arquivo dele mudou depois do `7325e94`), e os parâmetros também: janela de 10 páginas, no máximo 5 ciclos, `gpt-5.6-terra`, 5 páginas por região. As avaliações foram refeitas no caminho novo (`avaliar.py`, sem chamar a API), e o `arquivo_blocos` dos `_correcao.json` foi atualizado para o caminho novo.

- **edital-sorteio** (edital de sorteio público, 3 págs.), em 03/12/2026: aprovado no ciclo 1.
- **estatuto-ufam** (Estatuto da Universidade do Amazonas, 21 págs.), em 03/12/2026.
- **loman** (Lei Orgânica do Município de Manaus, atualizada até a Emenda 118, 161 págs.), em 03/12/2026.
- **L2928** (Lei Municipal n. 2.928/2022 de Manaus, PCCR da Área Não Específica, texto compilado, 61 págs.), em 07/12/2026, com `caffeinate` e o Python do miniconda. Usa só `text_extraction/out/L2928/paginas` (texto compilado). As 13 páginas da publicação original no DOM (`paginas_dom/`) ficaram de fora. A primeira tentativa, de 03/12/2026, carregou as 74 páginas juntas e parou no ciclo 1. O log dela está em `L2928_interrompido_74pags.log`. Os nós perdidos são a abertura (o identificador juntou epígrafe, ementa e preâmbulo num nível só) e incisos colados na mesma linha (Art. 4.º e 10), que foram engolidos e pioraram do ciclo 2 para o 5.
- **dou2-2026-12-07** (Diário Oficial da União, Seção 2, de 07/12/2026, 87 págs., cerca de 890 atos), de 08/12/2026 13:21 a 09/12/2026 04:30. Não foi aprovado em nenhum ciclo. O gabarito (3.702 nós) foi gerado por script e não foi revisado nó a nó; as regras estão no cabeçalho dele.
  - **Primeira tentativa:** caiu em 07/12/2026 às 20:06, com 77,9% do ciclo 1 feito, por falta de rede (`APIConnectionError`, erro de DNS). Antes de reiniciar, `completar_json` (`utils_llm.py`) passou a esperar e repetir a mesma chamada por até cerca de 1 h quando a conexão cai. O prompt e a resposta não mudam; é a única diferença de código em relação aos outros documentos.
  - **F1 exato por ciclo:** 0,702 / 0,457 / 0,337 / 0,284 / 0,650. A diretriz «um único bloco para o ato, seus artigos e sua assinatura» fez os atos engolirem os artigos nos ciclos 2 e 3. O ciclo 4 voltou a separar os artigos.
  - **Ciclo 4:** o 0,284 é um artefato da avaliação. O `avaliar.py` refaz as posições pelas âncoras. No bloco 853, o `offset_fim` anterior casa com a assinatura idêntica do ato seguinte («THIAGO MATOS PINTO»). Depois, o «Art. 3º Esta portaria entra em vigor…» casa 195 mil caracteres adiante, e 2.244 blocos ficam sem início. Medido pelos `pos_inicio`/`pos_fim` que o próprio pipeline gravou, o ciclo 4 dá 0,726 (o melhor da rodada), e os outros ciclos ficam iguais.
  - **Erros no último ciclo:**
    - incisos e alíneas quase todos engolidos (5/133 e 6/78);
    - o fecho de cada ato fica colado ao último artigo ou ao ato (497/857 fechos com início próprio);
    - o cabeçalho de página «Seção 2» vira bloco.

- **Erro dominante:** quase todo nó perdido no último ciclo é enumeração engolida.
- **NORMA-5421 (0,664 no último ciclo, 0,994 no ciclo 3):** perde 81 nós porque o `offset_fim` do inciso `VIII` foi localizado numa frase idêntica 11 mil caracteres adiante (camada exata do `anchor.py`).
- **Análise completa:** nota do Vault `Mestrado/Avaliação/Resultados e erros — 43 documentos.md`.

**Organização:** `{grupo}/{KEY}/{KEY}*`; os quatro documentos acrescentados têm `grupo` = `KEY`. Os `.log` ficam fora do git. Os arquivos da sec-rules saíram da árvore em 03/12/2026 e estão no commit `7325e94`; a linha dela na tabela fica como registro.

## Reavaliação pelas posições gravadas (14/12/2026)

Os `*_avaliacao.json` acima reencontram as âncoras (`offset_inicio`/`offset_fim`) no texto. Os `*_avaliacao_pos.json` usam o `pos_inicio`/`pos_fim` que o pipeline gravou em cada bloco (`python -m avaliacao.avaliar <prefixo> --posicoes --sufixo _pos`), o modo em que os baselines também são avaliados. Sem chamada à API.

- **Páginas conferidas:** antes de reavaliar, as páginas de cada documento foram regeneradas nesta máquina e conferidas bloco a bloco: `texto[pos_inicio:pos_fim]` é igual ao `texto` gravado em todos os blocos de todos os ciclos. As do TCU vieram de `scripts.dataset_tcu --refazer` (gabaritos e manifesto inalterados), as das leis de 2017 do RTF, as da `L13467` e da LGPD do `pdf_extract.py --estrategia texto`.
- **Fora:** o `edital-inep-064`. O `pdf_extract.py` desta máquina (pymupdf4llm 0.0.17) não gera as marcas `<mark>` das páginas originais, que não estão nesta máquina.

| Coleção | Docs | F1 exato, último ciclo (âncoras → posições) | F1 exato, melhor ciclo (âncoras → posições) |
|---|---|---|---|
| tcu | 29 | 0,964 → 0,964 | 0,985 → 0,985 |
| lei_2017 | 10 | 1,000 → 1,000 | 1,000 → 1,000 |
| L13467 | 1 | 1,000 → 1,000 | 1,000 → 1,000 |
| L13709compilado | 1 | 0,990 → 0,991 | 0,990 → 0,991 |
| edital-sorteio | 1 | 1,000 → 1,000 | 1,000 → 1,000 |
| estatuto-ufam | 1 | 0,970 → 0,970 | 0,986 → 0,986 |
| loman | 1 | 0,945 → 0,945 | 0,955 → 0,955 |
| L2928 | 1 | 0,919 → 0,919 | 0,943 → 0,943 |
| dou2-2026-12-07 | 1 | 0,650 → 0,651 | 0,702 → 0,726 |

13 documentos mudam em algum ciclo, quase sempre na terceira casa (maior diferença no último ciclo: NORMA-26102, 0,980 → 0,984). A única mudança grande é o ciclo 4 do DOU (0,284 → 0,726), o artefato de reancoragem descrito acima. A NORMA-5421 não muda: o salto de âncora dela aconteceu no próprio pipeline, que gravou as posições já deslocadas.
