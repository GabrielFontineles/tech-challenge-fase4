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
- diversidade: 1 - similaridade media entre os resultados (maior = mais variado);
- segundos: tempo da busca, para avaliar o custo do reranker.

Nas configuracoes com reranker, tambem guarda a maior nota do reranker em cada
pergunta, inclusive nas perguntas fora do escopo. A comparacao entre os dois
grupos orienta o criterio de abstencao (decisao D14).

Saidas em reports/: avaliacao_busca_resumo.csv, avaliacao_busca_detalhe.csv,
avaliacao_busca_resultados.csv (as avaliacoes recuperadas, para analise de erros)
e avaliacao_busca_escopo.csv (maior nota do reranker por pergunta).

Uso: python src/evaluation/avaliar_busca.py
"""

import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.retrieval.retriever import Buscador, Filtros, sem_acento

PERGUNTAS = Path("data/avaliacao/perguntas_teste.json")
REPORTS = Path("reports")
K = 10

CONFIGURACOES = {
    "so_semantica": {"modo": "semantica", "reranker": None},
    "so_bm25": {"modo": "lexical", "reranker": None},
    "hibrida": {"modo": "hibrida", "reranker": None},
    "hibrida_mmr_0.7": {"modo": "hibrida", "diversificar": True, "lambda_mmr": 0.7, "reranker": None},
    "hibrida_mmr_0.5": {"modo": "hibrida", "diversificar": True, "lambda_mmr": 0.5, "reranker": None},
    "hibrida_rerank_minilm": {"modo": "hibrida", "reranker": "minilm"},
    "hibrida_rerank_bge": {"modo": "hibrida", "reranker": "bge"},
    # a mesma busca sem os filtros de metadados: mede quanto eles ajudam (D22)
    "hibrida_rerank_bge_sem_filtros": {"modo": "hibrida", "reranker": "bge", "sem_filtros": True},
}
COM_RERANKER = [n for n, c in CONFIGURACOES.items() if c.get("reranker") and not c.get("sem_filtros")]


def consulta(pergunta: dict) -> str:
    """Texto enviado a busca. Quando o periodo da pergunta ja virou filtro, o campo
    "consulta" traz a pergunta sem ele, como fara o extrator de filtros: sem isso o
    reranker procura datas no texto das avaliacoes. A categoria fica na pergunta,
    porque descreve o assunto (D14)."""
    return pergunta.get("consulta", pergunta["pergunta"])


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
    # perguntas no escopo SEM evidencia na base (D22) ficam para a avaliacao das respostas
    no_escopo = [p for p in perguntas if p["escopo"] and not p.get("sem_evidencia")]
    print(f"Perguntas no escopo: {len(no_escopo)} | configuracoes: {len(CONFIGURACOES)}")
    print("Carregando indice e modelo...")
    buscador = Buscador()
    for nome in COM_RERANKER:   # carrega os modelos antes, para nao contar o download no tempo
        buscador.pontuar_reranker(CONFIGURACOES[nome]["reranker"], "teste", ["teste"])

    detalhe, resultados, escopo = [], [], []
    for p in no_escopo:
        relevante = criterio(p, temas)
        filtros = Filtros(**p["filtros"])
        for nome, cfg in CONFIGURACOES.items():
            inicio = time.perf_counter()
            cfg = dict(cfg)
            r = buscador.buscar(consulta(p), k=K, filtros=None if cfg.pop("sem_filtros", False) else filtros, **cfg)
            segundos = time.perf_counter() - inicio
            rel = [relevante(t, n) for t, n in zip(r["texto"], r["review_score"])]
            linha = {"id": p["id"], "pergunta": p["pergunta"], "configuracao": nome, **metricas(rel),
                     "diversidade": diversidade(buscador.vetores(r["review_id"].tolist())),
                     "segundos": segundos}
            detalhe.append(linha)
            if nome in COM_RERANKER:
                escopo.append({"id": p["id"], "escopo": True, "configuracao": nome,
                               "maior_nota": r["score_reranker"].max()})
            for pos, (_, x) in enumerate(r.iterrows(), start=1):
                resultados.append({"id": p["id"], "configuracao": nome, "posicao": pos,
                                   "relevante": rel[pos - 1], "review_id": x["review_id"],
                                   "nota": x["review_score"], "n_textos_iguais": x["n_textos_iguais"],
                                   "score_reranker": x.get("score_reranker", np.nan), "texto": x["texto"]})
        print(f"  {p['id']} ok")

    for p in [p for p in perguntas if not p["escopo"]]:
        for nome in COM_RERANKER:
            r = buscador.buscar(p["pergunta"], k=K, **CONFIGURACOES[nome])
            escopo.append({"id": p["id"], "escopo": False, "configuracao": nome,
                           "maior_nota": r["score_reranker"].max()})

    detalhe = pd.DataFrame(detalhe)
    resumo = (detalhe.groupby("configuracao", sort=False)
              [["precisao@10", "acerto@1", "acerto@5", "mrr", "diversidade", "segundos"]].mean().round(3))

    REPORTS.mkdir(exist_ok=True)
    resumo.to_csv(REPORTS / "avaliacao_busca_resumo.csv")
    detalhe.to_csv(REPORTS / "avaliacao_busca_detalhe.csv", index=False)
    pd.DataFrame(resultados).to_csv(REPORTS / "avaliacao_busca_resultados.csv", index=False)
    escopo = pd.DataFrame(escopo)
    escopo.to_csv(REPORTS / "avaliacao_busca_escopo.csv", index=False)

    print("\nMedia nas perguntas no escopo:")
    print(resumo.to_string())
    print("\nPrecisao@10 por pergunta:")
    print(detalhe.pivot(index="id", columns="configuracao", values="precisao@10")
          [list(CONFIGURACOES)].round(1).to_string())
    com_filtro = [p["id"] for p in no_escopo if p["filtros"]]
    sub = detalhe[detalhe["id"].isin(com_filtro)]
    print(f"\nContribuicao dos filtros de metadados ({len(com_filtro)} perguntas com filtro):")
    print(sub[sub["configuracao"].isin(["hibrida_rerank_bge", "hibrida_rerank_bge_sem_filtros"])]
          .groupby("configuracao")[["precisao@10", "acerto@1", "mrr"]].mean().round(3).to_string())
    print("\nMaior nota do reranker: perguntas no escopo x fora do escopo")
    print(escopo.groupby(["configuracao", "escopo"])["maior_nota"]
          .describe()[["min", "25%", "50%", "max"]].round(2).to_string())
    print(f"\nSalvo em {REPORTS}/avaliacao_busca_*.csv")


if __name__ == "__main__":
    main()
