"""
Testes da construcao da base de conhecimento.

Os testes de regra usam uma base minima montada aqui, com os mesmos nomes de
colunas da Olist, e rodam em qualquer clone. Os testes do arquivo gerado so
rodam depois de build_knowledge_base.py.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from src.knowledge_base.build_knowledge_base import construir, limpar_texto, montar_texto

PROCESSED = Path("data/processed")


def test_limpeza_preserva_acentos_e_normaliza_espacos():
    assert limpar_texto("  Produto  ótimo!\r\n\r\nChegou   antes ") == "Produto ótimo! Chegou antes"
    assert limpar_texto("...") == ""
    assert limpar_texto(None) == ""
    assert limpar_texto(float("nan")) == ""


def test_montar_texto_junta_titulo_e_comentario():
    assert montar_texto("Recomendo", "Chegou rápido") == "Recomendo. Chegou rápido"
    assert montar_texto("Ótimo!", "Chegou rápido") == "Ótimo! Chegou rápido"
    assert montar_texto("", "Chegou rápido") == "Chegou rápido"
    assert montar_texto("Bom", "bom") == "bom"


@pytest.fixture
def base_minima():
    reviews = pd.DataFrame({
        "review_id": ["r1", "r2", "r3", "r3", "r4"],
        "order_id": ["o1", "o2", "o3", "o4", "o5"],
        "review_score": [1, 5, 4, 4, 2],
        "review_comment_title": [None, "Recomendo", None, None, None],
        "review_comment_message": ["Não chegou ainda", "Chegou rápido", "Bom", "Bom", "..."],
        "review_creation_date": ["2018-01-10"] * 5,
        "review_answer_timestamp": ["2018-01-11"] * 5,
    })
    orders = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4", "o5"],
        "customer_id": ["c1", "c2", "c3", "c4", "c5"],
        "order_status": ["shipped", "delivered", "delivered", "delivered", "delivered"],
        "order_purchase_timestamp": ["2018-01-01 10:00:00"] * 5,
        "order_approved_at": ["2018-01-01 11:00:00"] * 5,
        "order_delivered_carrier_date": [None, "2018-01-02", "2018-01-02", "2018-01-02", "2018-01-02"],
        "order_delivered_customer_date": [None, "2018-01-05 09:00:00", "2018-01-20 18:00:00",
                                          "2018-01-05", "2018-01-05"],
        "order_estimated_delivery_date": ["2018-01-15 00:00:00"] * 5,
    })
    items = pd.DataFrame({
        "order_id": ["o1", "o2", "o2", "o2", "o3", "o4", "o5"],
        "order_item_id": [1, 1, 2, 3, 1, 1, 1],
        "product_id": ["p1", "p2", "p2", "p3", "p1", "p1", "p4"],
        "seller_id": ["s1"] * 7,
        "shipping_limit_date": ["2018-01-02"] * 7,
        "price": [10.0, 20.0, 20.0, 5.0, 10.0, 10.0, 7.0],
        "freight_value": [1.0, 2.0, 2.0, 1.0, 1.0, 1.0, 1.0],
    })
    products = pd.DataFrame({
        "product_id": ["p1", "p2", "p3", "p4"],
        "product_category_name": ["beleza_saude", "informatica_acessorios", "beleza_saude", None],
    })
    customers = pd.DataFrame({"customer_id": ["c1", "c2", "c3", "c4", "c5"],
                              "customer_state": ["SP", "RJ", "MG", "BA", "RS"]})
    traducao = pd.DataFrame({
        "product_category_name": ["beleza_saude", "informatica_acessorios"],
        "product_category_name_english": ["health_beauty", "computers_accessories"],
    })
    return {"reviews": reviews, "orders": orders, "items": items, "products": products,
            "customers": customers, "traducao": traducao}


def test_construir_aplica_as_regras(base_minima):
    docs, resumo = construir(base_minima)
    d = docs.set_index("review_id")

    # r3 aparece em dois pedidos: fica uma linha; r4 so tem "..." e sai
    assert resumo["etapas"] == {"avaliacoes_na_base": 5, "review_id_unicos": 4,
                                "com_texto_apos_limpeza": 3, "documentos_finais": 3}
    assert d.loc["r3", "n_pedidos_ligados"] == 2
    assert "r4" not in d.index

    # Texto e categoria principal do pedido (o2 tem 2 itens de informatica e 1 de beleza)
    assert d.loc["r2", "texto"] == "Recomendo. Chegou rápido"
    assert d.loc["r2", "categoria"] == "informatica_acessorios"
    assert d.loc["r2", "categoria_en"] == "computers_accessories"
    assert d.loc["r2", "n_categorias"] == 2

    # Atraso: o1 nao entregue (sem valor), o2 no prazo, o3 com 5 dias de atraso
    assert pd.isna(d.loc["r1", "entrega_atrasada"])
    assert not d.loc["r2", "entrega_atrasada"]
    assert d.loc["r3", "entrega_atrasada"] and d.loc["r3", "dias_atraso"] == 5

    assert d.loc["r1", "customer_state"] == "SP"
    assert d.loc["r1", "ano_mes"] == "2018-01"


@pytest.fixture(scope="module")
def docs_gerados():
    caminho = PROCESSED / "avaliacoes.parquet"
    if not caminho.exists():
        pytest.skip("Base nao gerada: rode src/knowledge_base/build_knowledge_base.py")
    return pd.read_parquet(caminho)


def test_base_gerada_integra(docs_gerados):
    assert docs_gerados["review_id"].is_unique
    assert (docs_gerados["texto"].str.len() > 0).all()
    assert docs_gerados["review_score"].between(1, 5).all()
    with open(PROCESSED / "resumo_base.json", encoding="utf-8") as f:
        resumo = json.load(f)
    assert resumo["etapas"]["documentos_finais"] == len(docs_gerados)
