"""
anchor.py — Matching tolerante de âncoras.

O LLM devolve trechos "copiados literalmente" (offset_inicio / offset_fim) que,
na prática, sofrem pequenas variações: marcação markdown, acentos, espaços em
branco colapsados, maiúsculas/minúsculas. Este módulo reencontra esses trechos
no texto-fonte com uma cascata de camadas de tolerância, preferindo a
ocorrência mais próxima.

É a parte "assustadora, porém isolada" do pipeline: mexa aqui apenas quando
estiver depurando por que uma âncora não foi localizada.
"""

import re
import unicodedata
from bisect import bisect_left


_MARKDOWN_CHARS = frozenset("_*#`~>")

# Tags HTML (`<u>`, `</u>`) e marcadores de página (`<!-- PÁGINA N -->`) aparecem
# no meio das frases do texto-fonte, mas o LLM as omite ao copiar uma âncora.
# Mantidas no texto normalizado, impedem o match de qualquer trecho que as
# atravesse — ex.: a fonte diz "terms more</u> favorable" e a âncora, "more favorable".
_TAG_HTML = re.compile(r"<[^<>]{1,40}>")

# Tamanho do sufixo usado na última camada de fallback (ver `_localizar_ancora`).
_SUFIXO = 40


def _normalizar(texto: str) -> tuple[str, list[int]]:
    """
    Normaliza `texto` para matching tolerante.

    Aplica, na ordem:
    1. Remove tags HTML e marcadores de página por inteiro.
    2. Remove marcadores markdown inline (`_ * # ` ~ >`).
    3. Colapsa qualquer sequência de whitespace em um único espaço.
    4. Decompõe acentos (NFD) e descarta caracteres combinantes.
    5. Converte para minúsculas.

    Retorna (normalizado, mapa) onde `mapa[i]` é a posição em `texto`
    original do char `normalizado[i]`. Permite recuperar offsets do
    texto original a partir de um match feito no espaço normalizado.
    """
    chars: list[str] = []
    mapa: list[int] = []
    prev_space = True  # evita espaço inicial

    tags    = [(m.start(), m.end()) for m in _TAG_HTML.finditer(texto)]
    idx_tag = 0
    i       = 0
    n       = len(texto)

    while i < n:
        while idx_tag < len(tags) and tags[idx_tag][1] <= i:
            idx_tag += 1
        if idx_tag < len(tags) and tags[idx_tag][0] <= i:
            i = tags[idx_tag][1]
            continue

        ch = texto[i]
        if ch in _MARKDOWN_CHARS:
            i += 1
            continue
        if ch.isspace():
            if not prev_space:
                chars.append(" ")
                mapa.append(i)
                prev_space = True
            i += 1
            continue

        decomp = unicodedata.normalize("NFD", ch)
        base = "".join(c for c in decomp if unicodedata.category(c) != "Mn")
        for c in base.lower():
            chars.append(c)
            mapa.append(i)
        prev_space = False
        i += 1

    return "".join(chars), mapa


_norm_cache_texto: str | None = None
_norm_cache_resultado: tuple[str, list[int]] | None = None


def _normalizar_texto_cached(texto: str) -> tuple[str, list[int]]:
    """Cache de identidade para a normalização do texto completo (reusado em toda iteração)."""
    global _norm_cache_texto, _norm_cache_resultado
    if _norm_cache_texto is not texto:
        _norm_cache_texto = texto
        _norm_cache_resultado = _normalizar(texto)
    return _norm_cache_resultado  # type: ignore[return-value]


def _localizar_ancora(
    texto: str,
    ancora: str,
    pos_busca: int = 0,
    preferir_sufixo: bool = False,
    mais_proximo: bool = True,
) -> tuple[int, int]:
    """
    Localiza `ancora` em `texto` a partir de `pos_busca` com matching em camadas.

    Estratégia
    ----------
    1. Âncora completa: a ocorrência **mais próxima** de `pos_busca` entre o
       `find()` exato e o `find()` na versão normalizada (tags e markdown
       removidos, whitespace colapsado, acentos removidos, lowercase), com a
       posição mapeada de volta para o texto original.
    2. Primeiros 80 chars (caso o LLM tenha truncado): idem, exato ou
       normalizado, o mais próximo.
    3. Só com `preferir_sufixo`: os últimos `_SUFIXO` chars, exato e normalizado.

    Por que o mais próximo, e não o exato primeiro: o LLM erra detalhes de
    whitespace ao copiar (devolveu "do cargo.\n\n" onde a fonte diz "do
    cargo.\nArt. 2º"). Se a mesma frase, com aquele whitespace, existe mais
    adiante — fórmulas como "nos afastamentos, impedimentos legais ou
    regulamentares do titular" se repetem 116 vezes no DOU —, o `find()` exato
    salta para lá e o bloco engole tudo no meio (195 mil chars no DOU de
    07/12/2026, 11 mil na NORMA-5421). Toda ocorrência exata também casa na
    versão normalizada, então a normalizada só ganha quando acha a âncora
    antes; com a exata na mesma posição, o resultado é o de antes.

    `mais_proximo=False` restaura a cascata antiga, em que o exato vence onde
    quer que esteja (exato completo, exato 80 chars, normalizado completo,
    normalizado 80 chars). É o que o `gabarito.py` usa: as âncoras do gabarito
    são escritas literalmente e às vezes só o markdown distingue duas delas
    (`**Art. 371.**` e `Art. 371.` na LOMAN, versão antiga e nova).

    `preferir_sufixo` vale apenas para `offset_fim`. O LLM corta a âncora no
    meio de uma palavra e às vezes reconstrói errado o pedaço inicial (escreveu
    "ity procurement" onde a fonte diz "ular procurement"), então o começo é
    justamente a parte não confiável e a camada 2 preserva o pedaço errado. O
    fim é o que ele copia corretamente — e é a posição que interessa. Nesse
    modo, apenas `pos_fim` do retorno é significativo.

    Retorna `(pos_inicio, pos_fim)` no texto original, com `pos_fim` exclusivo
    (posição imediatamente após o último char da âncora). `(-1, -1)` se nenhuma
    camada encontrar.
    """
    if not ancora:
        return -1, -1

    norm_texto, mapa = _normalizar_texto_cached(texto)
    # Primeiro índice normalizado cuja posição original é >= pos_busca
    # (`mapa` é não decrescente).
    norm_pos_busca = bisect_left(mapa, pos_busca)

    def _exato(alvo: str) -> tuple[int, int]:
        idx = texto.find(alvo, pos_busca)
        return (idx, idx + len(alvo)) if idx != -1 else (-1, -1)

    def _normalizado(alvo_norm: str, ate: int = -1) -> tuple[int, int]:
        """Match no texto normalizado; com `ate`, só se começar antes dessa posição original."""
        fim_n = bisect_left(mapa, ate) if ate != -1 else len(norm_texto)
        idx_n = norm_texto.find(alvo_norm, norm_pos_busca, fim_n + len(alvo_norm) - 1)
        if idx_n == -1 or idx_n >= fim_n:
            return -1, -1
        return mapa[idx_n], mapa[idx_n + len(alvo_norm) - 1] + 1

    if not mais_proximo:
        parcial = ancora[:80].strip()
        tem_parcial = bool(parcial) and parcial != ancora
        for achado in (_exato(ancora), _exato(parcial) if tem_parcial else (-1, -1)):
            if achado[0] != -1:
                return achado
        norm_ancora, _ = _normalizar(ancora)
        if not norm_ancora:
            return -1, -1
        achado = _normalizado(norm_ancora)
        if achado[0] != -1:
            return achado
        norm_parcial = norm_ancora[:80].strip()
        if norm_parcial and norm_parcial != norm_ancora:
            achado = _normalizado(norm_parcial)
            if achado[0] != -1:
                return achado
        if preferir_sufixo:
            sufixo = ancora[-_SUFIXO:].strip()
            if sufixo and sufixo != ancora:
                achado = _exato(sufixo)
                if achado[0] != -1:
                    return achado
                norm_sufixo, _ = _normalizar(sufixo)
                if norm_sufixo:
                    return _normalizado(norm_sufixo)
        return -1, -1

    def _mais_proximo(alvo: str) -> tuple[int, int]:
        exato = _exato(alvo)
        alvo_norm, _ = _normalizar(alvo)
        if not alvo_norm:
            return exato
        # Só interessa um match normalizado que comece antes do exato.
        norm = _normalizado(alvo_norm, exato[0])
        return norm if norm[0] != -1 else exato

    # Camada 1: âncora completa
    achado = _mais_proximo(ancora)
    if achado[0] != -1:
        return achado

    # Camada 2: primeiros 80 chars
    parcial = ancora[:80].strip()
    if parcial and parcial != ancora:
        achado = _mais_proximo(parcial)
        if achado[0] != -1:
            return achado

    # Camada 3: sufixo — descarta o início não confiável da âncora
    if preferir_sufixo:
        sufixo = ancora[-_SUFIXO:].strip()
        if sufixo and sufixo != ancora:
            achado = _mais_proximo(sufixo)
            if achado[0] != -1:
                return achado

    return -1, -1


def avancar_por_offset(
    texto_completo: str,
    offset_fim: str,
    pos_atual: int,
) -> int:
    """
    Localiza offset_fim no texto a partir de pos_atual e retorna a posição
    imediatamente após o fim do trecho. -1 se não encontrar.

    Delega para `_localizar_ancora`, que aplica matching tolerante
    (tags, markdown, whitespace, acentos, case).
    """
    _, pos_fim = _localizar_ancora(texto_completo, offset_fim, pos_atual, preferir_sufixo=True)
    return pos_fim


def localizar_trecho(
    texto_completo: str,
    offset_inicio: str,
    offset_fim: str,
    pos_busca_inicio: int = 0,
) -> tuple[int, int] | None:
    """
    Localiza o trecho completo do bloco usando offset_inicio e offset_fim
    como âncoras. Usa matching tolerante via `_localizar_ancora`.

    Retorna `(pos_ini, pos_fim)` — o bloco é `texto_completo[pos_ini:pos_fim]`
    e inclui o próprio offset_fim —, ou None se qualquer âncora não for
    encontrada.
    """
    if not offset_inicio or not offset_fim:
        return None

    pos_ini, _ = _localizar_ancora(texto_completo, offset_inicio, pos_busca_inicio)
    if pos_ini == -1:
        return None

    _, pos_fim = _localizar_ancora(texto_completo, offset_fim, pos_ini, preferir_sufixo=True)
    if pos_fim == -1:
        return None

    return pos_ini, pos_fim
