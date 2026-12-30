import os
import json
import argparse
from pipeline import registro, utils_llm
from pipeline.utils_files import carregar_paginas
from pipeline.corretor import segmentar_com_correcao
from pipeline.identificador import identificar_padrao



def _caminho_versionado(caminho: str) -> str:
    """
    Devolve um caminho livre, acrescentando `_v2`, `_v3`... se preciso.

    Resultados de rodadas anteriores são material de comparação manual e custam
    chamadas de API para refazer, então nunca são sobrescritos.
    """
    if not os.path.exists(caminho):
        return caminho

    base = caminho.removesuffix(".json")
    versao = 2
    while os.path.exists(f"{base}_v{versao}.json"):
        versao += 1
    return f"{base}_v{versao}.json"


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Identifica todos os blocos semânticos (segmentação, sem classificação) "
            "de um documento paginado via estratégia de janela deslizante, com "
            "correção iterativa do prompt a partir da análise dos blocos por um LLM."
        )
    )
    parser.add_argument("--diretorio",     required=True,        help="Diretório com os arquivos de página do documento.")
    parser.add_argument("--extensao",      default=".md",        help="Extensão dos arquivos de página (padrão: .md).")
    parser.add_argument("--saida",         default=None,         help="Caminho para salvar o resultado completo em JSON.")
    parser.add_argument("--model",         default="gpt-5.6-terra",     help="Modelo OpenAI a utilizar.")
    parser.add_argument("--janela-paginas",default=10, type=int, help="Número de páginas por janela de contexto (padrão: 10).")
    parser.add_argument("--max-ciclos",    default=0, type=int,  help="Teto de ciclos de segmentação + correção. 0 (padrão) roda até o analisador aprovar.")
    parser.add_argument("--paginas-amostra", default=5, type=int, help="Páginas por região (começo/meio/fim) enviadas ao identificador (padrão: 5).")
    parser.add_argument("--seed",          default=utils_llm.AMOSTRAGEM["seed"], type=int,
                        help="Seed enviado em toda chamada (de melhor esforço na API).")
    parser.add_argument("--reasoning-effort", default=utils_llm.AMOSTRAGEM["reasoning_effort"],
                        choices=["minimal", "low", "medium", "high"],
                        help="Esforço de raciocínio nos modelos gpt-5* (padrão: medium).")
    parser.add_argument("--hierarquia-gabarito", default=None, metavar="GABARITO",
                        help="Ablação A6: não chama o identificador e usa a hierarquia tirada deste "
                             "gabarito (avaliacao/hierarquia_gabarito.py).")
    args = parser.parse_args()

    registro.iniciar()
    utils_llm.AMOSTRAGEM.update(seed=args.seed, reasoning_effort=args.reasoning_effort)

    # ── Carregamento ──────────────────────────────────────────────────────────
    paginas = carregar_paginas(args.diretorio, extensao=args.extensao)

    # ── Identificação do padrão estrutural ────────────────────────────────────
    # Roda uma única vez, antes de qualquer segmentação, e lê uma amostra do
    # texto fonte — nunca os blocos. É o que impede o auditor de deduzir a
    # estrutura da própria saída que ele julga.

    if args.hierarquia_gabarito:
        # A6: a hierarquia certa no lugar da do identificador; o resto não muda.
        from avaliacao.hierarquia_gabarito import hierarquia_do_gabarito
        padrao_dict = {"hierarquia": hierarquia_do_gabarito(args.hierarquia_gabarito),
                       "origem": "gabarito", "gabarito": args.hierarquia_gabarito}
    else:
        padrao_dict = identificar_padrao(
            paginas,
            model=args.model,
            n_amostra=args.paginas_amostra,
        )
    # exibir_padrao(padrao_dict)
    print(padrao_dict)
    padrao = padrao_dict.get("hierarquia", "")

    # return 0

    # if not padrao[0]:
    #     print(f"Documento sem estrutura recorrente: {padrao[1]}")
    #     return 0


    # ── Pipeline de janela deslizante ─────────────────────────────────────────
    historico = []
    blocos, historico = segmentar_com_correcao(
        paginas,
        model=args.model,
        janela_paginas=args.janela_paginas,
        max_ciclos=args.max_ciclos,
        padrao=padrao,
    )

    # ── Persistência ──────────────────────────────────────────────────────────
    # `--saida` guarda apenas a lista de blocos, formato que `avaliar.py` espera.
    # A extração de cada ciclo vai para um arquivo próprio, no mesmo formato, e
    # o rastro da correção (diretrizes, análises) para um arquivo irmão.
    if args.saida:
        caminho = _caminho_versionado(args.saida)
        if caminho != args.saida:
            print(f"'{args.saida}' já existe — preservado.")

        # Cada documento tem sua pasta em resultados/ (`resultados/<doc>/<doc>.json`).
        os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(blocos, f, indent=2, ensure_ascii=False)
        print(f"Resultado salvo em: {caminho}")

        base = caminho.removesuffix(".json")

        # O padrão vai para um arquivo próprio: um padrão errado contamina todos
        # os ciclos, então precisa ficar auditável em vez de implícito.
        if padrao_dict:
            caminho_padrao = f"{base}_padrao.json"
            with open(caminho_padrao, "w", encoding="utf-8") as f:
                json.dump(padrao_dict, f, indent=2, ensure_ascii=False)
            print(f"Padrão estrutural salvo em: {caminho_padrao}")

        historico_correcao = []
        for entrada in historico:
            caminho_ciclo = f"{base}_ciclo{entrada['ciclo']}.json"
            with open(caminho_ciclo, "w", encoding="utf-8") as f:
                json.dump(entrada["blocos"], f, indent=2, ensure_ascii=False)
            print(f"Extração do ciclo {entrada['ciclo']} salva em: {caminho_ciclo}"
                  f" ({entrada['blocos_produzidos']} blocos)")

            historico_correcao.append({**{k: v for k, v in entrada.items() if k != "blocos"},
                             "arquivo_blocos": caminho_ciclo})

        if historico_correcao:
            caminho_correcao = f"{base}_correcao.json"
            with open(caminho_correcao, "w", encoding="utf-8") as f:
                json.dump(historico_correcao, f, indent=2, ensure_ascii=False)
            print(f"Histórico de correção salvo em: {caminho_correcao}")

        # Custo e tempo de cada chamada, e a procedência da execução (commit,
        # modelo, parâmetros, datas): ver `registro.py`.
        custo = registro.resumo_custo()
        with open(f"{base}_custo.json", "w", encoding="utf-8") as f:
            json.dump(custo, f, indent=2, ensure_ascii=False)
        t = custo["total"]
        print(f"Custo salvo em: {base}_custo.json ({t['chamadas']} chamadas, "
              f"{t['tokens_entrada']:,} tokens de entrada, {t['tokens_saida']:,} de saída, "
              f"{custo['tempo_total_s']} s)")

        execucao = registro.resumo_execucao(
            parametros=vars(args),
            amostragem={**utils_llm.parametros_amostragem(args.model),
                        "observacao": "temperatura padrão da API (1) nos modelos gpt-5*, que recusam 0"
                                      if args.model.startswith("gpt-5") else "temperatura 0"},
        )
        with open(f"{base}_execucao.json", "w", encoding="utf-8") as f:
            json.dump(execucao, f, indent=2, ensure_ascii=False)
        if execucao["alteracoes_nao_commitadas"]:
            print(f"⚠  Execução com código não commitado: {execucao['alteracoes_nao_commitadas']}")
        print(f"Procedência salva em: {base}_execucao.json")


if __name__ == "__main__":
    main()