"""
Indice vetorial - Tech Challenge Fase 4

Gera os embeddings das avaliacoes com o multilingual-e5-base (decisao D7) e
grava no ChromaDB, junto com os metadados usados nos filtros da busca.

Saidas (em data/index/, fora do Git):
- embeddings.npy e embeddings_ids.json: vetores salvos, para recriar o indice
  sem recalcular os embeddings (que levam ~11 minutos);
- chroma/: banco vetorial persistente, colecao "avaliacoes".

Uso:
    python src/indexing/build_index.py              # gera embeddings e indice
    python src/indexing/build_index.py --reusar     # recria o indice com os vetores salvos
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.config import (COLECAO, DOCS_PATH, EMBEDDINGS_IDS_PATH, EMBEDDINGS_PATH,
                        INDEX_DIR, MODELO_EMBEDDINGS, CHROMA_DIR)
from src.retrieval.retriever import ano_mes_num, situacao_entrega

LOTE_CHROMA = 2000


def metadados(docs):
    """Metadados por documento. O ChromaDB so aceita valores simples e nao nulos."""
    registros = []
    for linha in docs.itertuples(index=False):
        m = {
            "review_score": int(linha.review_score),
            "ano_mes": str(linha.ano_mes) if pd.notna(linha.ano_mes) else "desconhecido",
            # Versao numerica (AAAAMM): o ChromaDB so compara numeros em filtros de intervalo
            "ano_mes_num": ano_mes_num(linha.ano_mes) if pd.notna(linha.ano_mes) else 0,
            "categoria": str(linha.categoria) if pd.notna(linha.categoria) else "sem_categoria",
            "estado": str(linha.customer_state) if pd.notna(linha.customer_state) else "desconhecido",
            "entrega": situacao_entrega(linha.entrega_atrasada),
            "n_palavras": int(linha.n_palavras),
        }
        if pd.notna(linha.dias_atraso):
            m["dias_atraso"] = int(linha.dias_atraso)
        registros.append(m)
    return registros


def gerar_embeddings(textos):
    from sentence_transformers import SentenceTransformer
    modelo = SentenceTransformer(MODELO_EMBEDDINGS)
    inicio = time.perf_counter()
    vetores = modelo.encode([f"passage: {t}" for t in textos], batch_size=64,
                            normalize_embeddings=True, show_progress_bar=True)
    print(f"  {len(textos):,} embeddings em {(time.perf_counter() - inicio) / 60:.1f} min".replace(",", "."))
    return np.asarray(vetores, dtype=np.float32)


def gravar_chroma(cliente, ids, vetores, textos, metas, colecao=COLECAO):
    if colecao in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(colecao)
    col = cliente.create_collection(colecao, metadata={"hnsw:space": "cosine"})
    for i in range(0, len(ids), LOTE_CHROMA):
        fim = i + LOTE_CHROMA
        col.add(ids=ids[i:fim], embeddings=vetores[i:fim].tolist(),
                documents=textos[i:fim], metadatas=metas[i:fim])
    return col


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reusar", action="store_true",
                        help="usa os embeddings salvos em data/index/ em vez de recalcular")
    args = parser.parse_args()

    print("=" * 60)
    print(f"INDICE VETORIAL ({MODELO_EMBEDDINGS})")
    print("=" * 60)
    docs = pd.read_parquet(DOCS_PATH)
    ids, textos = docs["review_id"].tolist(), docs["texto"].tolist()
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    if args.reusar:
        salvos = json.loads(EMBEDDINGS_IDS_PATH.read_text(encoding="utf-8"))
        if salvos != ids:
            sys.exit("ERRO: os embeddings salvos nao correspondem a base atual. Rode sem --reusar.")
        vetores = np.load(EMBEDDINGS_PATH)
        print(f"  Reusando {len(vetores):,} embeddings salvos".replace(",", "."))
    else:
        vetores = gerar_embeddings(textos)
        np.save(EMBEDDINGS_PATH, vetores)
        EMBEDDINGS_IDS_PATH.write_text(json.dumps(ids), encoding="utf-8")

    import chromadb
    cliente = chromadb.PersistentClient(path=str(CHROMA_DIR))
    col = gravar_chroma(cliente, ids, vetores, textos, metadados(docs))
    print(f"  ChromaDB: colecao '{COLECAO}' com {col.count():,} documentos em {CHROMA_DIR}".replace(",", "."))


if __name__ == "__main__":
    main()
