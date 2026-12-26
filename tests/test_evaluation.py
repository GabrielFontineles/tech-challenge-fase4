"""
Testes do conjunto de perguntas e das metricas de avaliacao da busca.
"""

import re

import pytest

from src.evaluation.avaliar_busca import carregar_perguntas, criterio, metricas
from src.retrieval.retriever import Filtros


@pytest.fixture(scope="module")
def conjunto():
    return carregar_perguntas()


def test_conjunto_de_perguntas_e_valido(conjunto):
    temas, perguntas = conjunto
    ids = [p["id"] for p in perguntas]
    assert len(ids) == len(set(ids))
    assert sum(p["escopo"] and not p.get("sem_evidencia") for p in perguntas) == 26
    assert sum(not p["escopo"] for p in perguntas) == 6
    assert sum(bool(p.get("sem_evidencia")) for p in perguntas) == 4   # no escopo, sem evidencia na base
    for padrao in temas.values():
        re.compile(padrao)
    for p in perguntas:
        Filtros(**p["filtros"])            # filtros com nomes validos
        if p["escopo"] and not p.get("sem_evidencia"):
            assert set(p["relevante"]["temas"]) <= set(temas)
        else:
            assert p["relevante"] is None


def test_criterio_ignora_acentos_e_respeita_a_nota(conjunto):
    temas, perguntas = conjunto
    p01 = next(p for p in perguntas if p["id"] == "P01")   # nunca recebeu, nota ate 2
    relevante = criterio(p01, temas)
    assert relevante("Não recebi o produto", 1)
    assert relevante("NAO RECEBI ainda", 2)
    assert not relevante("Não recebi o produto", 5)         # fora da faixa de nota
    assert not relevante("Chegou antes do prazo", 1)


def test_metricas():
    m = metricas([False, True, False, False, False, True, False, False, False, False])
    assert m == {"precisao@10": 0.2, "acerto@1": 0.0, "acerto@5": 1.0, "mrr": 0.5}
    assert metricas([True] * 10)["precisao@10"] == 1.0
    vazio = metricas([])
    assert vazio["precisao@10"] == 0.0 and vazio["mrr"] == 0.0 and vazio["acerto@1"] == 0.0
    # Menos de 10 resultados: as posicoes vazias contam como nao relevantes
    assert metricas([True, True])["precisao@10"] == 0.2


def test_consulta_usa_o_tema_quando_existe():
    from src.evaluation.avaliar_busca import consulta
    assert consulta({"pergunta": "Reclamacoes de 2017?", "consulta": "Reclamacoes?"}) == "Reclamacoes?"
    assert consulta({"pergunta": "Reclamacoes?"}) == "Reclamacoes?"
