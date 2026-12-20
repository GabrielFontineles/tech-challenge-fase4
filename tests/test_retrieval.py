"""
Testes da busca hibrida e do indice.

Usam uma base pequena e um "embedding" de teste (contagem de palavras com
hashing), para rodar em qualquer clone sem baixar o modelo. O objetivo e
testar a logica (filtros, fusao, agrupamento, normalizacao de acentos), nao a
qualidade semantica do modelo, que e avaliada pelo conjunto de perguntas.
"""

import hashlib

import chromadb
import numpy as np
import pandas as pd
import pytest

from src.indexing.build_index import gravar_chroma, metadados
from src.retrieval.retriever import Buscador, Filtros, fundir_rrf, sem_acento, tokenizar

DIM = 64


def embedding_teste(texto):
    vetor = np.zeros(DIM, dtype=np.float32)
    for token in tokenizar(texto.replace("query: ", "").replace("passage: ", "")):
        vetor[int(hashlib.md5(token.encode()).hexdigest(), 16) % DIM] += 1.0
    norma = np.linalg.norm(vetor)
    return vetor / norma if norma else vetor


@pytest.fixture(scope="module")
def docs():
    return pd.DataFrame({
        "review_id": [f"r{i}" for i in range(1, 9)],
        "texto": [
            "Não recebi o produto até agora",
            "nao recebi meu pedido",
            "Produto chegou antes do prazo, recomendo",
            "muito bom",
            "Muito bom",
            "Veio quebrado e com defeito",
            "Entrega atrasada, demorou demais",
            "muito bom",
        ],
        "review_score": [1, 1, 5, 5, 5, 1, 2, 4],
        "categoria": ["cama_mesa_banho", "informatica_acessorios", "cama_mesa_banho", "beleza_saude",
                      "beleza_saude", "telefonia", "cama_mesa_banho", "beleza_saude"],
        "customer_state": ["SP", "RJ", "SP", "MG", "SP", "RJ", "BA", "SP"],
        "ano_mes": ["2017-11", "2018-03", "2018-05", "2018-01", "2018-02", "2017-06", "2018-03", "2018-04"],
        "entrega_atrasada": pd.array([pd.NA, True, False, False, False, False, True, False], dtype="boolean"),
        "dias_atraso": [np.nan, 5, -10, -3, -2, -1, 8, -4],
        "n_palavras": [6, 4, 7, 2, 2, 5, 4, 2],
    })


@pytest.fixture(scope="module")
def buscador(docs):
    cliente = chromadb.EphemeralClient()
    vetores = np.vstack([embedding_teste(t) for t in docs["texto"]])
    colecao = gravar_chroma(cliente, docs["review_id"].tolist(), vetores, docs["texto"].tolist(),
                            metadados(docs), colecao="teste")
    return Buscador(docs=docs, colecao=colecao, codificar=embedding_teste, reranker_padrao=None)


def test_tokenizar_remove_acentos_e_mantem_negacao():
    assert sem_acento("Não Recebi") == "nao recebi"
    assert tokenizar("Não recebi o produto!") == ["nao", "recebi", "o", "produto"]


def test_metadados_do_indice(docs):
    m = metadados(docs)
    assert m[0]["entrega"] == "nao_entregue" and "dias_atraso" not in m[0]
    assert m[1]["entrega"] == "atrasada" and m[1]["dias_atraso"] == 5
    assert m[2]["entrega"] == "no_prazo" and m[2]["ano_mes_num"] == 201805


def test_filtros_viram_condicoes_do_chroma():
    assert Filtros().para_chroma() is None
    assert Filtros(nota_max=2).para_chroma() == {"review_score": {"$lte": 2}}
    f = Filtros(nota_max=2, entrega=["atrasada"], periodo_inicio="2018-01").para_chroma()
    assert f == {"$and": [{"review_score": {"$lte": 2}}, {"entrega": {"$in": ["atrasada"]}},
                          {"ano_mes_num": {"$gte": 201801}}]}


def test_rrf_premia_quem_aparece_nas_duas_listas():
    fusao = fundir_rrf({"semantico": ["a", "b", "c"], "bm25": ["c", "d"]})
    assert fusao["review_id"].tolist()[0] == "c"
    assert set(fusao["review_id"]) == {"a", "b", "c", "d"}
    assert fusao.loc[fusao["review_id"] == "c", "rank_bm25"].item() == 1


def test_busca_acha_com_e_sem_acento(buscador):
    for pergunta in ["não recebi", "nao recebi"]:
        ids = buscador.buscar(pergunta, k=2)["review_id"].tolist()
        assert set(ids) == {"r1", "r2"}


def test_filtros_valem_nas_duas_buscas(buscador):
    r = buscador.buscar("produto", k=10, filtros=Filtros(nota_max=2, estados=["RJ"]))
    assert set(r["review_id"]) <= {"r2", "r6"}
    assert (r["review_score"] <= 2).all()

    r = buscador.buscar("entrega", k=10, filtros=Filtros(entrega=["atrasada"], periodo_inicio="2018-01"))
    assert set(r["review_id"]) <= {"r2", "r7"}


def test_textos_identicos_sao_agrupados_com_contagem(buscador):
    r = buscador.buscar("muito bom", k=10)
    iguais = r[r["texto"].str.lower() == "muito bom"]
    assert len(iguais) == 1
    assert iguais["n_textos_iguais"].item() == 3

    r = buscador.buscar("muito bom", k=10, filtros=Filtros(estados=["SP"]))
    assert r.loc[r["texto"].str.lower() == "muito bom", "n_textos_iguais"].item() == 2


def test_filtro_sem_resultados_devolve_vazio(buscador):
    assert buscador.buscar("produto", filtros=Filtros(estados=["AC"])).empty


def test_mmr_evita_candidatos_redundantes():
    from src.retrieval.retriever import mmr
    vetores = np.array([[1, 0], [0.99, 0.141], [0, 1]], dtype=np.float32)
    vetores /= np.linalg.norm(vetores, axis=1, keepdims=True)
    relevancia = np.array([1.0, 0.95, 0.6])
    assert mmr(relevancia, vetores, k=2, lambda_=1.0) == [0, 1]   # so relevancia: o quase-igual entra
    assert mmr(relevancia, vetores, k=2, lambda_=0.5) == [0, 2]   # com diversidade: o diferente entra


def test_repetidos_nao_ocupam_a_lista_da_busca(docs, buscador):
    # "muito bom" aparece 3 vezes; a busca semantica deve devolver 3 textos diferentes, nao 3 copias
    total = len(docs)
    mascara = Filtros().mascara(buscador.docs)
    semantica = buscador.busca_semantica("muito bom", Filtros(), n=3, total=total,
                                         representantes=buscador._representantes(mascara))
    textos = docs.set_index("review_id").loc[semantica["review_id"], "texto"].str.lower()
    assert textos.is_unique and len(semantica) == 3


def test_diversificacao_mantem_o_mais_relevante_e_os_metadados(buscador):
    com = buscador.buscar("não recebi o produto", k=3, diversificar=True)
    sem = buscador.buscar("não recebi o produto", k=3)
    assert com["review_id"].iloc[0] == sem["review_id"].iloc[0]
    assert {"review_score", "entrega", "n_textos_iguais", "posicao_fusao"} <= set(com.columns)


def test_texto_repetido_respeita_o_filtro_e_soma_as_duas_buscas():
    # O mesmo texto com notas diferentes: com filtro de nota baixa, o resultado
    # deve mostrar a avaliacao de nota baixa, e o texto deve aparecer uma vez so
    docs = pd.DataFrame({
        "review_id": ["a", "b", "c", "d", "e", "f"],
        "texto": ["muito bom", "muito bom", "produto quebrado", "chegou rapido",
                  "veio errado", "demorou demais"],
        "review_score": [5, 1, 1, 5, 2, 2],
        "categoria": ["x"] * 6, "customer_state": ["SP"] * 6, "ano_mes": ["2018-01"] * 6,
        "entrega_atrasada": pd.array([False] * 6, dtype="boolean"),
        "dias_atraso": [-1.0] * 6, "n_palavras": [2] * 6,
    })
    colecao = gravar_chroma(chromadb.EphemeralClient(), docs["review_id"].tolist(),
                            np.vstack([embedding_teste(t) for t in docs["texto"]]),
                            docs["texto"].tolist(), metadados(docs), colecao="repetidos")
    b = Buscador(docs=docs, colecao=colecao, codificar=embedding_teste, reranker_padrao=None)

    r = b.buscar("muito bom", k=5, filtros=Filtros(nota_max=2))
    linha = r[r["texto"] == "muito bom"]
    assert linha["review_id"].tolist() == ["b"] and (r["review_score"] <= 2).all()

    r = b.buscar("muito bom", k=5)
    linha = r[r["texto"] == "muito bom"]
    assert len(linha) == 1 and linha["n_textos_iguais"].item() == 2
    assert linha["rank_semantico"].notna().item() and linha["rank_bm25"].notna().item()


def test_busca_sem_resultado_lexical_mantem_as_colunas(buscador):
    r = buscador.buscar("xyzw", k=3)   # palavra inexistente: o BM25 nao acha nada
    assert "rank_bm25" in r.columns and r["rank_bm25"].isna().all()


def test_modos_de_busca(buscador):
    lexical = buscador.buscar("não recebi", k=5, modo="lexical")
    assert lexical["rank_semantico"].isna().all() and lexical["rank_bm25"].notna().all()
    semantica = buscador.buscar("não recebi", k=5, modo="semantica")
    assert semantica["rank_bm25"].isna().all() and semantica["rank_semantico"].notna().all()
    with pytest.raises(ValueError):
        buscador.buscar("não recebi", modo="outro")


def reranker_teste(pares):
    """Nota = quantas palavras da pergunta aparecem no texto (sem acento)."""
    return [len(set(tokenizar(p)) & set(tokenizar(t))) for p, t in pares]


def test_reranker_reordena_e_guarda_a_nota(docs):
    colecao = gravar_chroma(chromadb.EphemeralClient(), docs["review_id"].tolist(),
                            np.vstack([embedding_teste(t) for t in docs["texto"]]),
                            docs["texto"].tolist(), metadados(docs), colecao="rerank")
    b = Buscador(docs=docs, colecao=colecao, codificar=embedding_teste,
                 rerankers={"teste": reranker_teste}, reranker_padrao="teste")
    r = b.buscar("entrega atrasada demorou", k=3)   # usa o reranker padrao
    assert "score_reranker" in r.columns
    assert "score_reranker" not in b.buscar("entrega atrasada demorou", k=3, reranker=None).columns
    r = b.buscar("entrega atrasada demorou", k=3, reranker="teste")
    assert r["texto"].iloc[0] == "Entrega atrasada, demorou demais"
    assert r["score_reranker"].is_monotonic_decreasing
    assert "posicao_fusao" in r.columns

    # So os n_rerank primeiros da fusao sao reavaliados
    assert len(b.buscar("produto", k=10, reranker="teste", n_rerank=3)) == 3


def test_reranker_desconhecido(buscador):
    with pytest.raises(ValueError):
        buscador.buscar("produto", reranker="nao_existe")
