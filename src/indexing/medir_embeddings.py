"""
Mede velocidade e qualidade basica de modelos de embeddings na maquina local.

Compara os modelos multilingues E5 (small e base) em uma amostra de avaliacoes:
- tempo por avaliacao e estimativa para a base inteira;
- se o modelo aproxima frases equivalentes (com e sem acento, sinonimos)
  e separa frases de sentido oposto.

O resultado orienta a escolha do modelo (docs/decisoes_tecnicas.md, D7).
Uso: python src/indexing/medir_embeddings.py [--amostra 500]
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

MODELOS = ["intfloat/multilingual-e5-small", "intfloat/multilingual-e5-base"]

# (pergunta, avaliacao parecida, avaliacao de sentido diferente)
PARES = [
    ("não recebi o produto", "nao recebi meu pedido ate agora", "produto chegou antes do prazo"),
    ("entrega atrasada", "o pedido demorou muito para chegar", "chegou rapidinho, recomendo"),
    ("produto de boa qualidade", "material excelente, muito bem acabado", "veio quebrado e com defeito"),
    ("recebi o produto errado", "mandaram outra cor e outro modelo", "veio exatamente como no anuncio"),
]


def cos(a, b):
    return float(np.dot(a, b))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--amostra", type=int, default=500)
    args = parser.parse_args()

    docs = pd.read_parquet(Path("data/processed/avaliacoes.parquet"))
    amostra = docs["texto"].sample(args.amostra, random_state=42).tolist()
    print(f"Base: {len(docs):,} avaliacoes | amostra: {args.amostra}\n".replace(",", "."))

    for nome in MODELOS:
        inicio = time.perf_counter()
        modelo = SentenceTransformer(nome)
        carga = time.perf_counter() - inicio

        inicio = time.perf_counter()
        modelo.encode([f"passage: {t}" for t in amostra], batch_size=64, normalize_embeddings=True)
        por_doc = (time.perf_counter() - inicio) / len(amostra)
        estimativa_min = por_doc * len(docs) / 60

        acertos = 0
        print(f"== {nome}")
        print(f"   carga: {carga:.0f} s | {por_doc * 1000:.1f} ms por avaliacao | "
              f"base inteira: ~{estimativa_min:.0f} min")
        for pergunta, parecida, oposta in PARES:
            q = modelo.encode(f"query: {pergunta}", normalize_embeddings=True)
            p, o = modelo.encode([f"passage: {parecida}", f"passage: {oposta}"], normalize_embeddings=True)
            sp, so = cos(q, p), cos(q, o)
            acertos += sp > so
            print(f"   {'OK ' if sp > so else 'ERRO'} '{pergunta}': parecida {sp:.3f} | oposta {so:.3f}")
        print(f"   pares corretos: {acertos}/{len(PARES)}\n")


if __name__ == "__main__":
    main()
