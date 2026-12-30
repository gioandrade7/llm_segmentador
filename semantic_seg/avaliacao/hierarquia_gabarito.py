"""
hierarquia_gabarito.py — Hierarquia de marcadores tirada do gabarito (ablação A6).

A A6 troca a resposta do identificador pela hierarquia que o gabarito marca, no
mesmo formato, para separar os erros do identificador dos erros do segmentador
e do auditor: o resto do pipeline não muda. O formato é o que o identificador
mais escreve (`_padrao.json` das 141 execuções da Fase 1): um nível por linha,
do mais externo ao mais interno, sem numeração, com o nome do nível e os
marcadores entre parênteses — `Artigo (Art. 1º, Art. 12, Art. 25)`.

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
- Cada nível traz até `N_EXEMPLOS` marcadores, tirados das âncoras do gabarito
  (`marcador`): o do primeiro nó do nível e outros espalhados pelo documento,
  todos diferentes. Unidade sem marcador (epígrafe, órgão, ato, rubrica…) mostra
  as primeiras `PALAVRAS_SEM_MARCADOR` palavras.

Uso:
    python -m avaliacao.hierarquia_gabarito gabarito/NORMA-6140.md
    python -m avaliacao.hierarquia_gabarito gabarito/*.md          # vários
"""

import argparse
import contextlib
import io
import re

from avaliacao.gabarito import _FAMILIAS, _ORDEM, ler_esboco

N_EXEMPLOS = 3
PALAVRAS_SEM_MARCADOR = 4

# Marcadores no começo de uma âncora, do mais específico ao mais geral.
MARCADORES = [re.compile(p) for p in (
    r"^Art\.?\s*\d+(?:\.\d+)*(?:\s*\.?\s*[º°o](?![a-z]))?(?:\s*-\s*[A-Z]\b)?\.?",   # Art. 1º, Art.103-A., Art. 1 o
    r"^§\s*\d+\s*(?:\.?[º°o](?![a-z]))?",                                         # § 1º, § 1.º, §6º
    r"^Parágrafo\s+(?i:único)\.?",
    r"^(?i:CAP[IÍ]TULO|SUBSE[CÇ][AÃ]O|SE[CÇ][AÃ]O|T[IÍ]TULO|ANEXO|TITLE)\s+[IVXLCDMivxlcdm\d]+\b",  # CAPÍTULO I, TITLE II
    r"^SEC\.\s*\d+[A-Z]?\.",                                                     # SEC. 203A.
    r"^\([a-zA-Z0-9]+\)",                                                            # (a), (1), (ii), (I)
    r"^[IVXLCDM]+\)?\s*[-–—.]",                                                   # I –, II -, IV., III) -
    r"^[a-z]\)",                                                                  # a)
    r"^\d+(?:\.\d+)*\.(?=\s|$)",                                                   # 1., 4.1., 8.3.1.
    r"^N[º°o]\s*\d+(?:\.\d+)*",                                                    # Nº 1.193, N° 402
)]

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


def marcador(ancora: str) -> str:
    """O marcador que abre a âncora; sem marcador, as primeiras palavras."""
    texto = re.sub(r"^[\s\[*_>#]+", "", ancora)
    for padrao in MARCADORES:
        if m := padrao.match(texto):
            return " ".join(m.group(0).split())
    palavras = re.sub(r"[*_]", "", texto).split()
    return " ".join(palavras[:PALAVRAS_SEM_MARCADOR]).rstrip(",;:—-– ")


def _escolher_exemplos(ancoras: list[str]) -> list[str]:
    """Até N_EXEMPLOS marcadores distintos: o primeiro e outros de posições espalhadas."""
    if len(ancoras) > 1:
        candidatas = [ancoras[round(i * (len(ancoras) - 1) / 9)] for i in range(10)]
    else:
        candidatas = ancoras
    escolhidos = []
    for a in [*candidatas[:1], *candidatas, *ancoras]:
        m = marcador(a)
        if m and m not in escolhidos:
            escolhidos.append(m)
        if len(escolhidos) == N_EXEMPLOS:
            break
    return escolhidos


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
    for tipo, k in sorted(niveis, key=chave):
        nome = NOMES.get(tipo, tipo.capitalize())
        if k:
            nome += f" dentro de {nome.lower()}" + (f" ({k + 1}º grau)" if k > 1 else "")
        linhas.append(f"{nome} ({', '.join(_escolher_exemplos(niveis[(tipo, k)]['ancoras']))})")
    return "\n".join(linhas)


def main():
    parser = argparse.ArgumentParser(description="Mostra a hierarquia que a A6 tira de cada gabarito.")
    parser.add_argument("gabaritos", nargs="+")
    args = parser.parse_args()
    for caminho in args.gabaritos:
        print(f"== {caminho}\n{hierarquia_do_gabarito(caminho)}\n")


if __name__ == "__main__":
    main()
