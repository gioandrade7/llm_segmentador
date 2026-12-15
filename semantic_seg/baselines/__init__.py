"""Baselines da avaliação do segmentador.

Um módulo por baseline (B1 LexML Parser, B2 normasbr, B3 regex do padrão,
B4 LLM em passada única, B5 LumberChunker, B6 TextTiling, B7 híbrido,
B8 Fernandes et al.). Cada um grava `{prefixo}_ciclo1.json` com `pos_inicio`
e `pos_fim` em cada bloco, para ser avaliado pelo mesmo `avaliacao.avaliar`
que o pipeline.
"""
