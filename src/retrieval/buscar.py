"""
Busca pela linha de comando, para inspecionar a recuperacao.

Exemplos:
    python src/retrieval/buscar.py "não recebi o produto" --nota-max 2
    python src/retrieval/buscar.py "entrega atrasada" --entrega atrasada --de 2017-11 --ate 2018-03
    python src/retrieval/buscar.py "qualidade do produto" --nota-min 4 --categoria cama_mesa_banho
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.config import RERANKER_PADRAO, RERANKERS
from src.retrieval.retriever import Buscador, Filtros


def main():
    p = argparse.ArgumentParser(description="Busca hibrida nas avaliacoes da Olist")
    p.add_argument("pergunta")
    p.add_argument("-k", type=int, default=10, help="quantidade de resultados (padrao: 10)")
    p.add_argument("--nota-min", type=int, default=1)
    p.add_argument("--nota-max", type=int, default=5)
    p.add_argument("--entrega", nargs="+", choices=["no_prazo", "atrasada", "nao_entregue"])
    p.add_argument("--categoria", nargs="+")
    p.add_argument("--estado", nargs="+")
    p.add_argument("--de", help="periodo inicial, AAAA-MM")
    p.add_argument("--ate", help="periodo final, AAAA-MM")
    p.add_argument("--diversificar", action="store_true",
                   help="liga o MMR (experimental, ver decisao D11), para comparar com a ordem da fusao")
    p.add_argument("--reranker", choices=sorted(RERANKERS) + ["nenhum"], default=RERANKER_PADRAO,
                   help=f"cross-encoder que reordena os primeiros candidatos (padrao: {RERANKER_PADRAO}, D14)")
    a = p.parse_args()

    filtros = Filtros(nota_min=a.nota_min, nota_max=a.nota_max, entrega=a.entrega,
                      categorias=a.categoria, estados=a.estado, periodo_inicio=a.de, periodo_fim=a.ate)
    print("Carregando indice e modelo...")
    resultado = Buscador().buscar(a.pergunta, k=a.k, filtros=filtros, diversificar=a.diversificar,
                                  reranker=None if a.reranker == "nenhum" else a.reranker)
    if resultado.empty:
        print("Nenhuma avaliacao atende aos filtros.")
        return

    print(f'\nPergunta: "{a.pergunta}"\n')
    for i, r in resultado.iterrows():
        sem = f"{r['rank_semantico']:.0f}" if pd.notna(r.get("rank_semantico")) else "-"
        lex = f"{r['rank_bm25']:.0f}" if pd.notna(r.get("rank_bm25")) else "-"
        iguais = f" | {r['n_textos_iguais']} avaliacoes com este texto" if r["n_textos_iguais"] > 1 else ""
        nota = f" | reranker: {r['score_reranker']:.2f}" if "score_reranker" in r else ""
        print(f"{i + 1:>2}. [nota {r['review_score']}] {r['texto']}")
        print(f"    {r['categoria']} | {r['customer_state']} | {r['ano_mes']} | entrega: {r['entrega']}"
              f" | posicao semantica: {sem} | BM25: {lex} | fusao: {r['posicao_fusao']}{nota}{iguais}")


if __name__ == "__main__":
    main()
