"""
rodar_rodada.py — Roda `main.py` e `avaliar.py` em lote, um processo por documento.

Por padrão cobre os documentos da avaliação (`avaliacao/PROTOCOLO.md`, seção 3) menos o
DOU: as normas de `gabarito/tcu_amostra.json`, as leis de 2017 com gabarito, `L13467`,
`L13709compilado`, `edital-sorteio`, `estatuto-ufam`, `loman` e `L2928` (`GRUPOS_PADRAO`).
`dou2-2026-12-07`, `edital-inep-064` e `sec-rules` só entram pedidos em `--grupos` ou
`--documentos`. Cada documento fica em `{raiz}/{grupo}/{KEY}/{KEY}`, com a saída de
cada processo em `{KEY}.log` e início e fim de cada documento em `{raiz}/status.txt`.
Os documentos mais longos entram primeiro, porque determinam a duração da rodada.

Uma rodada interrompida retoma de onde parou: documento com `_avaliacao.json` é
pulado, e documento já segmentado só é avaliado. Como `main.py` grava no fim, um
processo que caiu não deixa resultado parcial e recomeça do zero.

Uso:
    python -m scripts.rodar_rodada --raiz resultados/rodada --simular    # só lista os comandos
    python -m scripts.rodar_rodada --raiz resultados/rodada
    python -m scripts.rodar_rodada --raiz resultados/rodada --grupos lei_2017   # só as leis
    python -m scripts.rodar_rodada --raiz resultados/rodada --documentos NORMA-1516 sec-rules
    python -m scripts.rodar_rodada --raiz resultados/repeticao1 --grupos dou2-2026-12-07   # o DOU, à parte
    python -m scripts.rodar_rodada --raiz resultados/a6/repeticao1 --hierarquia-do-gabarito  # ablação A6
"""

import argparse
import glob
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import registro  # noqa: E402  (procedência da rodada)

DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINAS = os.path.join(DIR, "..", "text_extraction", "out")
_trava = threading.Lock()
# Marca, em `extras`, que cada documento recebe o próprio gabarito em `--hierarquia-gabarito` (A6).
HIERARQUIA_DO_GABARITO = "<hierarquia do gabarito>"

# Documentos de uma página por arquivo em `text_extraction/out/<KEY>/paginas`; o grupo é a própria KEY.
AVULSOS = ("L13467", "L13709compilado", "edital-sorteio", "estatuto-ufam", "loman", "L2928",
           "dou2-2026-12-07", "edital-inep-064", "sec-rules")
# Rodados sem pedir. Fora: o DOU (custo; decisão de 14/12/2026), o edital-inep-064 (sem as
# páginas originais) e a sec-rules (gabarito em rascunho).
GRUPOS_PADRAO = ("tcu", "lei_2017", "L13467", "L13709compilado", "edital-sorteio", "estatuto-ufam",
                 "loman", "L2928")


def documentos() -> list[tuple[str, str, str]]:
    """`(grupo, key, pasta das páginas)` de cada documento, do mais longo ao mais curto (em bytes)."""
    with open(os.path.join(DIR, "gabarito", "tcu_amostra.json"), encoding="utf-8") as f:
        docs = [("tcu", n["key"], os.path.join(PAGINAS, "tcu", n["key"])) for n in json.load(f)["normas"]]
    for gabarito in glob.glob(os.path.join(DIR, "gabarito", "LEI-2017-*.md")):
        key = os.path.splitext(os.path.basename(gabarito))[0]
        docs.append(("lei_2017", key, os.path.join(PAGINAS, "lei_2017", key)))
    for key in AVULSOS:
        docs.append((key, key, os.path.join(PAGINAS, key, "paginas")))
    return docs


def tamanho(doc: tuple[str, str, str]) -> int:
    """Bytes das páginas do documento (por caracteres, não por páginas: L13467 e
    L13709compilado têm 2 páginas gigantes cada). -1 quando a pasta não existe."""
    if not os.path.isdir(doc[2]):
        return -1
    return sum(os.path.getsize(os.path.join(doc[2], f)) for f in os.listdir(doc[2]))


def registrar(raiz: str, mensagem: str) -> None:
    linha = f"{time.strftime('%H:%M:%S')} {mensagem}"
    print(linha, flush=True)
    with _trava, open(os.path.join(raiz, "status.txt"), "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def comandos(doc: tuple[str, str, str], raiz: str, janela: int, max_ciclos: int, amostra: int,
             extras: list[str]) -> tuple[str, list[list[str]]]:
    """Prefixo do documento e o que falta rodar para ele."""
    grupo, key, paginas = doc
    prefixo = os.path.join(raiz, grupo, key, key)
    if os.path.exists(f"{prefixo}_avaliacao.json"):
        return prefixo, []
    if HIERARQUIA_DO_GABARITO in extras:
        i = extras.index(HIERARQUIA_DO_GABARITO)
        extras = [*extras[:i], "--hierarquia-gabarito", os.path.join("gabarito", f"{key}.md"), *extras[i + 1:]]
    segmentar = [sys.executable, "-m", "pipeline.main", "--diretorio", paginas, "--saida", f"{prefixo}.json",
                 "--janela-paginas", str(janela), "--max-ciclos", str(max_ciclos),
                 "--paginas-amostra", str(amostra), *extras]
    # Pelas posições gravadas pelo pipeline, não pelas âncoras (ver avaliacao/avaliar.py).
    avaliar = [sys.executable, "-m", "avaliacao.avaliar", prefixo, "--posicoes"]
    return prefixo, ([avaliar] if os.path.exists(f"{prefixo}.json") else [segmentar, avaliar])


def rodar(doc: tuple[str, str, str], raiz: str, janela: int, max_ciclos: int, amostra: int,
          extras: list[str]) -> int:
    """Roda o que falta do documento e devolve o código de saída do primeiro passo que falhar."""
    prefixo, passos = comandos(doc, raiz, janela, max_ciclos, amostra, extras)
    nome = f"{doc[0]}/{doc[1]}"
    if not passos:
        registrar(raiz, f"pulado {nome}")
        return 0

    os.makedirs(os.path.dirname(prefixo), exist_ok=True)
    registrar(raiz, f"início {nome}")
    codigo = 0
    with open(f"{prefixo}.log", "a", encoding="utf-8") as log:
        for passo in passos:
            codigo = subprocess.run(passo, cwd=DIR, stdout=log, stderr=subprocess.STDOUT).returncode
            if codigo:
                break
    registrar(raiz, f"fim    {nome} exit={codigo}")
    return codigo


def main():
    parser = argparse.ArgumentParser(description="Roda o pipeline e a avaliação em lote.")
    parser.add_argument("--raiz", required=True, help="pasta da rodada, relativa a semantic_seg/")
    parser.add_argument("--janela-paginas", default=10, type=int)
    parser.add_argument("--max-ciclos", default=5, type=int)
    parser.add_argument("--paginas-amostra", default=5, type=int,
                        help="páginas por região (começo/meio/fim) lidas pelo identificador")
    parser.add_argument("--paralelo", default=31, type=int, help="documentos ao mesmo tempo")
    parser.add_argument("--grupos", nargs="+", default=None,
                        help=f"roda estes grupos em vez dos padrão ({', '.join(GRUPOS_PADRAO)}); "
                             f"também: dou2-2026-12-07, edital-inep-064, sec-rules")
    parser.add_argument("--documentos", nargs="+", default=None,
                        help="roda só estes documentos (ex.: NORMA-1516 sec-rules)")
    parser.add_argument("--simular", action="store_true", help="lista os comandos sem rodar nada")
    parser.add_argument("--seed", default=None, type=int, help="repassado ao pipeline.main (padrão dele: 42)")
    parser.add_argument("--reasoning-effort", default=None, help="repassado ao pipeline.main (padrão dele: medium)")
    parser.add_argument("--hierarquia-do-gabarito", action="store_true",
                        help="ablação A6: cada documento usa a hierarquia do seu gabarito, sem identificador")
    args = parser.parse_args()
    extras = [*(["--seed", str(args.seed)] if args.seed is not None else []),
              *(["--reasoning-effort", args.reasoning_effort] if args.reasoning_effort else []),
              *([HIERARQUIA_DO_GABARITO] if args.hierarquia_do_gabarito else [])]

    grupos = args.grupos or (None if args.documentos else GRUPOS_PADRAO)
    docs = [d for d in documentos()
            if (grupos is None or d[0] in grupos)
            and (args.documentos is None or d[1] in args.documentos)]
    sem_paginas = [f"{d[0]}/{d[1]}" for d in docs if tamanho(d) < 0]
    if sem_paginas:
        print(f"✗ Sem páginas em text_extraction/out/ para: {', '.join(sem_paginas)}")
        print("  (as do TCU saem de `python -m scripts.dataset_tcu --refazer`)")
        sys.exit(1)
    docs.sort(key=lambda d: -tamanho(d))
    if args.simular:
        for doc in docs:
            _, passos = comandos(doc, args.raiz, args.janela_paginas, args.max_ciclos, args.paginas_amostra, extras)
            print(f"{doc[0]}/{doc[1]}: {' && '.join(' '.join(p[1:]) for p in passos) or 'pulado'}")
        return

    os.makedirs(os.path.join(DIR, args.raiz), exist_ok=True)
    os.chdir(DIR)
    # Procedência da rodada; cada documento grava também o seu `_execucao.json`.
    # Uma rodada retomada acrescenta uma entrada em vez de apagar a anterior.
    caminho_exec = os.path.join(args.raiz, "execucao.json")
    entradas = json.load(open(caminho_exec, encoding="utf-8")) if os.path.exists(caminho_exec) else []
    entradas.append({"inicio": datetime.now().astimezone().isoformat(timespec="seconds"),
                     "comando": sys.argv, "parametros": vars(args),
                     "documentos": [f"{d[0]}/{d[1]}" for d in docs], **registro.procedencia()})
    with open(caminho_exec, "w", encoding="utf-8") as f:
        json.dump(entradas, f, indent=2, ensure_ascii=False)
    with ThreadPoolExecutor(args.paralelo) as pool:
        codigos = list(pool.map(lambda d: rodar(d, args.raiz, args.janela_paginas, args.max_ciclos,
                                                args.paginas_amostra, extras), docs))
    entradas[-1]["fim"] = datetime.now().astimezone().isoformat(timespec="seconds")
    with open(caminho_exec, "w", encoding="utf-8") as f:
        json.dump(entradas, f, indent=2, ensure_ascii=False)
    falhas = [f"{d[0]}/{d[1]}" for d, c in zip(docs, codigos) if c]
    registrar(args.raiz, f"TODOS TERMINARAM ({len(docs) - len(falhas)} ok, {len(falhas)} com erro)")
    if falhas:
        print("Com erro:", ", ".join(falhas))
        sys.exit(1)


if __name__ == "__main__":
    main()
