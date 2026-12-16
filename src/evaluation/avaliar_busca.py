"""
Avaliacao da recuperacao - Tech Challenge Fase 4

Roda as perguntas de teste (data/avaliacao/perguntas_teste.json) em varias
configuracoes de busca e mede a qualidade das 10 primeiras avaliacoes.

Relevancia (decisao D12): uma avaliacao e relevante para a pergunta se o texto,
sem acentos e em minusculas, contem algum dos padroes dos temas da pergunta e a
nota esta na faixa pedida. E um criterio automatico e reprodutivel, com um vies
conhecido: favorece a busca por palavra-chave e nao reconhece parafrases que
fujam dos padroes. Por isso as metricas servem para comparar configuracoes, e a
lista dos resultados fica salva para inspecao manual.

Metricas por pergunta (so as perguntas no escopo):
- precisao@10: fracao das 10 posicoes ocupadas por avaliacoes relevantes;
- acerto@1 e acerto@5: se ha alguma relevante na 1a posicao / nas 5 primeiras;
- MRR: 1 / posicao da primeira relevante (0 se nenhuma);
- diversidade: 1 - similaridade media entre os resultados (maior = mais variado).

Saidas em reports/: avaliacao_busca_resumo.csv, avaliacao_busca_detalhe.csv e
avaliacao_busca_resultados.csv (as avaliacoes recuperadas, para analise de erros).

Uso: python src/evaluation/avaliar_busca.py
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.retrieval.retriever import Buscador, Filtros, sem_acento

PERGUNTAS = Path("data/avaliacao/perguntas_teste.json")
REPORTS = Path("reports")
K = 10

CONFIGURACOES = {
    "so_semantica": {"modo": "semantica"},
    "so_bm25": {"modo": "lexical"},
    "hibrida": {"modo": "hibrida"},
    "hibrida_mmr_0.7": {"modo": "hibrida", "diversificar": True, "lambda_mmr": 0.7},
    "hibrida_mmr_0.5": {"modo": "hibrida", "diversificar": True, "lambda_mmr": 0.5},
}


def carregar_perguntas(caminho=PERGUNTAS):
    with open(caminho, encoding="utf-8") as f:
        conjunto = json.load(f)
    return conjunto["temas"], conjunto["perguntas"]


def criterio(pergunta, temas):
    """Funcao (texto, nota) -> bool que decide se uma avaliacao e relevante."""
    rel = pergunta["relevante"]
    padrao = re.compile("|".join(f"(?:{temas[t]})" for t in rel["temas"]))
    nota_min, nota_max = rel.get("nota_min", 1), rel.get("nota_max", 5)
    return lambda texto, nota: bool(padrao.search(sem_acento(texto))) and nota_min <= nota <= nota_max


def metricas(relevantes, k=K):
    """Recebe a lista de relevancia (bool) na ordem dos resultados."""
    relevantes = list(relevantes)[:k]
    primeira = next((i for i, r in enumerate(relevantes, start=1) if r), None)
    return {
        "precisao@10": sum(relevantes) / k,
        "acerto@1": float(bool(relevantes[:1]) and relevantes[0]),
        "acerto@5": float(any(relevantes[:5])),
        "mrr": 1.0 / primeira if primeira else 0.0,
    }


def diversidade(vetores):
    if len(vetores) < 2:
        return np.nan
    sim = vetores @ vetores.T
    return float(1.0 - sim[~np.eye(len(sim), dtype=bool)].mean())


def main():
    temas, perguntas = carregar_perguntas()
    no_escopo = [p for p in perguntas if p["escopo"]]
    print(f"Perguntas no escopo: {len(no_escopo)} | configuracoes: {len(CONFIGURACOES)}")
    print("Carregando indice e modelo...")
    buscador = Buscador()

    detalhe, resultados = [], []
    for p in no_escopo:
        relevante = criterio(p, temas)
        filtros = Filtros(**p["filtros"])
        for nome, cfg in CONFIGURACOES.items():
            r = buscador.buscar(p["pergunta"], k=K, filtros=filtros, **cfg)
            rel = [relevante(t, n) for t, n in zip(r["texto"], r["review_score"])]
            linha = {"id": p["id"], "pergunta": p["pergunta"], "configuracao": nome, **metricas(rel),
                     "diversidade": diversidade(buscador.vetores(r["review_id"].tolist()))}
            detalhe.append(linha)
            for pos, (_, x) in enumerate(r.iterrows(), start=1):
                resultados.append({"id": p["id"], "configuracao": nome, "posicao": pos,
                                   "relevante": rel[pos - 1], "review_id": x["review_id"],
                                   "nota": x["review_score"], "n_textos_iguais": x["n_textos_iguais"],
                                   "texto": x["texto"]})
        print(f"  {p['id']} ok")

    detalhe = pd.DataFrame(detalhe)
    resumo = (detalhe.groupby("configuracao", sort=False)
              [["precisao@10", "acerto@1", "acerto@5", "mrr", "diversidade"]].mean().round(3))

    REPORTS.mkdir(exist_ok=True)
    resumo.to_csv(REPORTS / "avaliacao_busca_resumo.csv")
    detalhe.to_csv(REPORTS / "avaliacao_busca_detalhe.csv", index=False)
    pd.DataFrame(resultados).to_csv(REPORTS / "avaliacao_busca_resultados.csv", index=False)

    print("\nMedia nas perguntas no escopo:")
    print(resumo.to_string())
    print("\nPrecisao@10 por pergunta:")
    print(detalhe.pivot(index="id", columns="configuracao", values="precisao@10")
          [list(CONFIGURACOES)].round(1).to_string())
    print(f"\nSalvo em {REPORTS}/avaliacao_busca_*.csv")


if __name__ == "__main__":
    main()
