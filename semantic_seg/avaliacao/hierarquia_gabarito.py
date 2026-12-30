"""
hierarquia_gabarito.py — Hierarquia de marcadores tirada do gabarito (ablação A6).

A A6 troca a resposta do identificador pela hierarquia que o gabarito marca, no
mesmo formato (um nível por linha, do mais externo ao mais interno), para
separar os erros do identificador dos erros do segmentador e do auditor: o resto
do pipeline não muda.

Regras da conversão, fixas e sem olhar resultado nenhum:
- Cada tipo de nó do gabarito é um nível, menos o `fecho`: o fecho é definido
  pelas regras de corte (`utils_llm.REGRAS_DE_CORTE`), que valem para todo
  documento, e o identificador nunca é perguntado sobre ele.
- Um tipo aninhado nele mesmo vira um nível por profundidade dessa auto-
  -aninhação: `1.` › `4.1.` › `8.3.1.` no edital (todos `número`), `(i)` › `(I)`
  no `sec-rules` (ambos `romano`).
- Ordem, do mais externo ao mais interno: a de `gabarito._ORDEM`, a mesma que
  valida a árvore (órgão › unidade › ato › capítulo › seção › subseção › artigo
  › parágrafo › inciso › alínea › item). Os tipos sem posição nela (epígrafe,
  preâmbulo, título, anexo…) entram logo antes do capítulo, na ordem em que
  aparecem. As famílias de marcador (`letra`, `número`, `romano`…), que não têm
  ordem fixa entre si, seguem a profundidade média dos seus nós.
- Cada nível traz até `N_EXEMPLOS` exemplos de como a unidade começa, tirados das
  âncoras do gabarito tal como estão escritas: o primeiro nó do nível e mais
  outros espalhados pelo documento, com primeira palavra diferente.

Uso:
    python -m avaliacao.hierarquia_gabarito gabarito/NORMA-6140.md
    python -m avaliacao.hierarquia_gabarito gabarito/*.md          # vários
"""

import argparse
import contextlib
import io

from avaliacao.gabarito import _FAMILIAS, _ORDEM, ler_esboco

N_EXEMPLOS = 3
PALAVRAS_EXEMPLO = 6     # palavras de cada âncora mostradas como exemplo

NOMES = {
    "epígrafe": "Epígrafe", "ementa": "Ementa", "preâmbulo": "Preâmbulo", "título": "Título",
    "capítulo": "Capítulo", "seção": "Seção", "subseção": "Subseção", "subsubseção": "Subsubseção",
    "artigo": "Artigo", "parágrafo": "Parágrafo", "inciso": "Inciso", "alínea": "Alínea",
    "item": "Item", "anexo": "Anexo", "órgão": "Órgão", "unidade": "Unidade", "ato": "Ato",
    "resumo": "Resumo", "palavras-chave": "Palavras-chave", "referências": "Referências",
    "referência": "Referência", "letra": "Letra minúscula", "número": "Número",
    "romano": "Algarismo romano", "maiúscula": "Letra maiúscula", "letra-dupla": "Letra dupla",
    "continuação": "Continuação",
}
FORA = {"fecho"}


def _exemplo(ancora: str) -> str:
    palavras = ancora.split()
    return " ".join(palavras[:PALAVRAS_EXEMPLO]) + (" …" if len(palavras) > PALAVRAS_EXEMPLO else "")


def _escolher_exemplos(ancoras: list[str]) -> list[str]:
    """Até N_EXEMPLOS âncoras com primeira palavra distinta, a partir de posições espalhadas."""
    if not ancoras:
        return []
    candidatas = [ancoras[round(i * (len(ancoras) - 1) / 9)] for i in range(10)] if len(ancoras) > 1 else ancoras
    escolhidas, vistas = [], set()
    for a in [ancoras[0], *candidatas, *ancoras]:
        chave = a.split()[0] if a.split() else a
        if chave in vistas:
            continue
        vistas.add(chave)
        escolhidas.append(a)
        if len(escolhidas) == N_EXEMPLOS:
            break
    return [_exemplo(a) for a in escolhidas]


def hierarquia_do_gabarito(caminho: str) -> str:
    """Texto da hierarquia, no formato que `main.py` passa ao segmentador e ao auditor."""
    with contextlib.redirect_stdout(io.StringIO()):
        _, nos = ler_esboco(caminho)
    niveis: dict[tuple[str, int], dict] = {}
    for i, no in enumerate(nos):
        if no["tipo"] in FORA:
            continue
        k, pai = 0, no["pai"]
        while pai is not None:
            k += nos[pai]["tipo"] == no["tipo"]
            pai = nos[pai]["pai"]
        nivel = niveis.setdefault((no["tipo"], k), {"primeiro": i, "profundidades": [], "ancoras": []})
        nivel["profundidades"].append(no["profundidade"])
        nivel["ancoras"].append(no["ancora"])

    def chave(nivel: tuple[str, int]):
        tipo, k = nivel
        n = niveis[nivel]
        media = sum(n["profundidades"]) / len(n["profundidades"])
        return (_ORDEM.get(tipo, 0.5), media if tipo in _FAMILIAS else k, n["primeiro"])

    linhas = []
    for n, (tipo, k) in enumerate(sorted(niveis, key=chave), start=1):
        nome = NOMES.get(tipo, tipo.capitalize())
        if k:
            nome += f" dentro de {nome.lower()}" + (f" ({k + 1}º grau)" if k > 1 else "")
        exemplos = "; ".join(f"«{e}»" for e in _escolher_exemplos(niveis[(tipo, k)]["ancoras"]))
        linhas.append(f"nível {n}: {nome} — {exemplos}")
    return "\n".join(linhas)


def main():
    parser = argparse.ArgumentParser(description="Mostra a hierarquia que a A6 tira de cada gabarito.")
    parser.add_argument("gabaritos", nargs="+")
    args = parser.parse_args()
    for caminho in args.gabaritos:
        print(f"== {caminho}\n{hierarquia_do_gabarito(caminho)}\n")


if __name__ == "__main__":
    main()
