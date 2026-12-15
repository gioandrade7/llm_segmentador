"""
registro.py — Custo, tempo e procedência de uma execução.

Cada chamada ao LLM passa por `completar_json`, que anota aqui a etapa
(`identificador`, `segmentador`, `auditor`), o ciclo, os tokens devolvidos
pela API e a latência. O `main.py` grava o resumo em `{saida}_custo.json` e a
procedência da execução (commit, modelo, parâmetros, datas) em
`{saida}_execucao.json`.

O custo em US$ não é calculado aqui: depende de uma tabela de preços com
data, aplicada depois sobre os tokens. Assim uma mudança de preço não
invalida os registros.

Estado global de módulo: cada execução do pipeline é um processo (o
`rodar_rodada` abre um por documento), então não há duas execuções
misturando registros.
"""

import os
import platform
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime

CHAMADAS: list[dict] = []
_ciclo_atual: int | None = None
_inicio: float | None = None
_inicio_iso: str | None = None


def iniciar() -> None:
    """Marca o início da execução (relógio de parede)."""
    global _inicio, _inicio_iso
    _inicio = time.time()
    _inicio_iso = datetime.now().astimezone().isoformat(timespec="seconds")


def definir_ciclo(ciclo: int | None) -> None:
    """Ciclo de correção a que as próximas chamadas pertencem (`None` fora do laço)."""
    global _ciclo_atual
    _ciclo_atual = ciclo


def anotar(etapa: str, model: str, response, latencia: float, espera_rede: float, json_valido: bool) -> None:
    """Registra uma chamada concluída. `response` é o objeto devolvido pela API."""
    u = response.usage
    det_saida = getattr(u, "completion_tokens_details", None)
    det_entrada = getattr(u, "prompt_tokens_details", None)
    CHAMADAS.append({
        "etapa": etapa,
        "ciclo": _ciclo_atual,
        "modelo_pedido": model,
        "modelo_devolvido": response.model,
        "tokens_entrada": u.prompt_tokens,
        "tokens_entrada_cache": getattr(det_entrada, "cached_tokens", None) or 0,
        "tokens_saida": u.completion_tokens,
        "tokens_raciocinio": getattr(det_saida, "reasoning_tokens", None) or 0,
        "latencia_s": round(latencia, 3),
        "espera_rede_s": round(espera_rede, 1),
        "json_valido": json_valido,
    })


def _somar(chamadas: list[dict]) -> dict:
    return {
        "chamadas": len(chamadas),
        "json_invalido": sum(1 for c in chamadas if not c["json_valido"]),
        "tokens_entrada": sum(c["tokens_entrada"] for c in chamadas),
        "tokens_entrada_cache": sum(c["tokens_entrada_cache"] for c in chamadas),
        "tokens_saida": sum(c["tokens_saida"] for c in chamadas),
        "tokens_raciocinio": sum(c["tokens_raciocinio"] for c in chamadas),
        "latencia_s": round(sum(c["latencia_s"] for c in chamadas), 1),
    }


def resumo_custo() -> dict:
    """Totais da execução, por etapa e por ciclo, mais a lista de chamadas.

    `tempo_total_s` é o relógio de parede do processo; `latencia_s` soma a
    duração das chamadas. Os dois diferem pelo trabalho local e, numa rodada em
    lote, nenhum deles é afetado pelo paralelismo entre documentos.
    `tokens_saida` já inclui `tokens_raciocinio` (é como a API conta).
    """
    por_etapa, por_ciclo = defaultdict(list), defaultdict(list)
    for c in CHAMADAS:
        por_etapa[c["etapa"]].append(c)
        por_ciclo[str(c["ciclo"]) if c["ciclo"] is not None else "fora_do_laco"].append(c)
    return {
        "tempo_total_s": round(time.time() - _inicio, 1) if _inicio else None,
        "total": _somar(CHAMADAS),
        "por_etapa": {k: _somar(v) for k, v in por_etapa.items()},
        "por_ciclo": {k: _somar(v) for k, v in por_ciclo.items()},
        "chamadas": CHAMADAS,
    }


def _git(*args: str) -> str | None:
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        return subprocess.run(["git", *args], cwd=raiz, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def procedencia() -> dict:
    """Commit do código e ambiente. `alteracoes_nao_commitadas` lista arquivos rastreados modificados."""
    try:
        from importlib.metadata import version
        versao_openai = version("openai")
    except Exception:
        versao_openai = None
    sujos = _git("status", "--porcelain", "--untracked-files=no")
    return {
        "commit": _git("rev-parse", "HEAD"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "alteracoes_nao_commitadas": sujos.splitlines() if sujos else [],
        "python": sys.version.split()[0],
        "openai": versao_openai,
        "plataforma": platform.platform(),
    }


def resumo_execucao(parametros: dict, amostragem: dict) -> dict:
    """Procedência completa da execução, para `{saida}_execucao.json`."""
    return {
        "inicio": _inicio_iso,
        "fim": datetime.now().astimezone().isoformat(timespec="seconds"),
        "comando": sys.argv,
        "parametros": parametros,
        "amostragem": amostragem,
        "modelos_devolvidos": sorted({c["modelo_devolvido"] for c in CHAMADAS}),
        **procedencia(),
    }
