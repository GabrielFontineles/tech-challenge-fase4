"""
Construcao da base de conhecimento - Tech Challenge Fase 4

Le os CSVs da Olist em data/raw/, seleciona as avaliacoes com texto, limpa os
comentarios e junta os metadados do pedido (nota, data, entrega, categoria do
produto e estado do cliente). Salva um documento por avaliacao em
data/processed/avaliacoes.parquet e um resumo de cada etapa em
data/processed/resumo_base.json.

Decisoes (detalhadas em docs/decisoes_tecnicas.md):
- Selecao: so entram avaliacoes com titulo ou comentario apos a limpeza.
- Texto do documento: titulo + comentario. O texto original fica guardado
  para exibicao como evidencia.
- Limpeza leve: normaliza quebras de linha e espacos e remove caracteres de
  controle. Acentos, maiusculas e pontuacao ficam, porque o modelo de
  embeddings e multilingue e usa essas pistas.
- review_id repetido: a Olist liga a mesma avaliacao a mais de um pedido.
  Fica uma linha por review_id, com o primeiro pedido; a quantidade de
  pedidos ligados fica registrada.
- Atraso: data de entrega ao cliente contra a data estimada. Pedido nao
  entregue fica sem valor (nao e tratado como "no prazo").
- Categoria: a categoria mais frequente entre os itens do pedido, em
  portugues e em ingles.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
PROCESSED = Path("data/processed")

ARQUIVOS = {
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "traducao": "product_category_name_translation.csv",
}

_CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_QUEBRAS = re.compile(r"\s*[\r\n]+\s*")
_ESPACOS = re.compile(r"[ \t ]+")
_TEM_LETRA_OU_NUMERO = re.compile(r"[^\W_]", re.UNICODE)


def limpar_texto(texto):
    """Limpeza leve: preserva acentos, caixa e pontuacao."""
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return ""
    t = unicodedata.normalize("NFC", str(texto))
    t = _CONTROLE.sub(" ", t)
    t = _QUEBRAS.sub(" ", t)
    t = _ESPACOS.sub(" ", t).strip()
    # Texto so com pontuacao ou simbolos ("...", "-") nao carrega informacao
    return t if _TEM_LETRA_OU_NUMERO.search(t) else ""


def montar_texto(titulo, comentario):
    """Junta titulo e comentario num unico texto de documento."""
    partes = [p for p in (titulo, comentario) if p]
    if len(partes) == 2 and partes[0].lower() == partes[1].lower():
        return partes[1]
    if len(partes) == 2 and partes[0][-1] not in ".!?:;":
        return f"{partes[0]}. {partes[1]}"
    return " ".join(partes)


def carregar(raw=RAW):
    faltando = [n for n in ARQUIVOS.values() if not (raw / n).exists()]
    if faltando:
        sys.exit(f"ERRO: arquivos ausentes em {raw}/: {faltando}\n"
                 "Baixe a base no Kaggle (ver data/README.md).")
    return {k: pd.read_csv(raw / n) for k, n in ARQUIVOS.items()}


def categoria_por_pedido(items, products, traducao):
    """Categoria mais frequente entre os itens de cada pedido."""
    itens = items[["order_id", "product_id", "price", "freight_value"]].merge(
        products[["product_id", "product_category_name"]], on="product_id", how="left")
    itens = itens.merge(traducao, on="product_category_name", how="left")
    itens["product_category_name"] = itens["product_category_name"].fillna("sem_categoria")
    itens["product_category_name_english"] = itens["product_category_name_english"].fillna("no_category")

    contagem = (itens.groupby(["order_id", "product_category_name", "product_category_name_english"])
                .size().rename("n").reset_index()
                .sort_values(["order_id", "n", "product_category_name"], ascending=[True, False, True]))
    principal = contagem.drop_duplicates("order_id")[
        ["order_id", "product_category_name", "product_category_name_english"]]

    por_pedido = itens.groupby("order_id").agg(
        n_itens=("product_id", "size"),
        n_categorias=("product_category_name", "nunique"),
        valor_itens=("price", "sum"),
        valor_frete=("freight_value", "sum"),
    ).reset_index()
    return por_pedido.merge(principal, on="order_id", how="left").rename(columns={
        "product_category_name": "categoria",
        "product_category_name_english": "categoria_en",
    })


def construir(dados):
    reviews = dados["reviews"].copy()
    etapas = {"avaliacoes_na_base": int(len(reviews))}

    # 1. review_id repetido (mesma avaliacao ligada a mais de um pedido)
    reviews["n_pedidos_ligados"] = reviews.groupby("review_id")["order_id"].transform("nunique")
    reviews = reviews.drop_duplicates("review_id", keep="first")
    etapas["review_id_unicos"] = int(len(reviews))

    # 2. Limpeza e selecao das avaliacoes com texto
    reviews["titulo"] = reviews["review_comment_title"].map(limpar_texto)
    reviews["comentario"] = reviews["review_comment_message"].map(limpar_texto)
    reviews["texto"] = [montar_texto(t, c) for t, c in zip(reviews["titulo"], reviews["comentario"])]
    reviews = reviews[reviews["texto"] != ""].copy()
    etapas["com_texto_apos_limpeza"] = int(len(reviews))

    # 3. Metadados do pedido
    orders = dados["orders"].copy()
    for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    orders = orders.merge(dados["customers"][["customer_id", "customer_state"]], on="customer_id", how="left")
    entregue = orders["order_delivered_customer_date"].notna()
    orders["dias_atraso"] = (orders["order_delivered_customer_date"].dt.normalize()
                             - orders["order_estimated_delivery_date"].dt.normalize()).dt.days
    orders["entrega_atrasada"] = pd.array(
        [bool(d > 0) if e else pd.NA for d, e in zip(orders["dias_atraso"], entregue)], dtype="boolean")
    orders["dias_entrega"] = (orders["order_delivered_customer_date"]
                              - orders["order_purchase_timestamp"]).dt.days

    pedidos = orders[["order_id", "order_status", "order_purchase_timestamp", "customer_state",
                      "dias_entrega", "dias_atraso", "entrega_atrasada"]]
    pedidos = pedidos.merge(
        categoria_por_pedido(dados["items"], dados["products"], dados["traducao"]),
        on="order_id", how="left")

    docs = reviews.merge(pedidos, on="order_id", how="left")
    docs["data_compra"] = docs["order_purchase_timestamp"].dt.strftime("%Y-%m-%d")
    docs["ano_mes"] = docs["order_purchase_timestamp"].dt.strftime("%Y-%m")
    docs["n_palavras"] = docs["texto"].str.split().str.len()
    docs["texto_repetido"] = docs["texto"].str.lower().duplicated(keep=False)

    colunas = ["review_id", "order_id", "review_score", "titulo", "comentario", "texto",
               "n_palavras", "texto_repetido", "n_pedidos_ligados", "data_compra", "ano_mes",
               "order_status", "customer_state", "categoria", "categoria_en", "n_itens",
               "n_categorias", "valor_itens", "valor_frete", "dias_entrega", "dias_atraso",
               "entrega_atrasada"]
    docs = docs[colunas].sort_values("review_id").reset_index(drop=True)

    etapas["documentos_finais"] = int(len(docs))
    resumo = {
        "etapas": etapas,
        "notas": {str(k): int(v) for k, v in docs["review_score"].value_counts().sort_index().items()},
        "com_titulo": int((docs["titulo"] != "").sum()),
        "com_comentario": int((docs["comentario"] != "").sum()),
        "palavras_mediana": float(docs["n_palavras"].median()),
        "ate_3_palavras": int((docs["n_palavras"] <= 3).sum()),
        "com_texto_repetido": int(docs["texto_repetido"].sum()),
        "review_ligado_a_varios_pedidos": int((docs["n_pedidos_ligados"] > 1).sum()),
        "sem_data_entrega": int(docs["entrega_atrasada"].isna().sum()),
        "entregues_com_atraso": int(docs["entrega_atrasada"].fillna(False).sum()),
        "sem_categoria": int(docs["categoria"].isin(["sem_categoria"]).sum() + docs["categoria"].isna().sum()),
        "periodo": [docs["data_compra"].min(), docs["data_compra"].max()],
    }
    return docs, resumo


def main():
    print("=" * 60)
    print("BASE DE CONHECIMENTO - avaliacoes da Olist")
    print("=" * 60)
    docs, resumo = construir(carregar())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    docs.to_parquet(PROCESSED / "avaliacoes.parquet", index=False)
    with open(PROCESSED / "resumo_base.json", "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)

    for etapa, n in resumo["etapas"].items():
        print(f"  {etapa:<26} {n:>7,}".replace(",", "."))
    print(f"\n  Notas: {resumo['notas']}")
    print(f"  Mediana de palavras: {resumo['palavras_mediana']:.0f} | ate 3 palavras: {resumo['ate_3_palavras']}")
    print(f"  Texto repetido: {resumo['com_texto_repetido']} | entregues com atraso: "
          f"{resumo['entregues_com_atraso']} | sem data de entrega: {resumo['sem_data_entrega']}")
    print(f"  Sem categoria: {resumo['sem_categoria']} | periodo: {resumo['periodo'][0]} a {resumo['periodo'][1]}")
    print(f"\nSalvo em {PROCESSED}/avaliacoes.parquet e {PROCESSED}/resumo_base.json")


if __name__ == "__main__":
    main()
