"""Caminhos e parametros compartilhados pelo projeto."""

from pathlib import Path

DOCS_PATH = Path("data/processed/avaliacoes.parquet")
INDEX_DIR = Path("data/index")
CHROMA_DIR = INDEX_DIR / "chroma"
EMBEDDINGS_PATH = INDEX_DIR / "embeddings.npy"
EMBEDDINGS_IDS_PATH = INDEX_DIR / "embeddings_ids.json"

MODELO_EMBEDDINGS = "intfloat/multilingual-e5-base"
COLECAO = "avaliacoes"

# Busca hibrida
CANDIDATOS_POR_BUSCA = 100   # quantos resultados cada busca (semantica e BM25) entrega para a fusao
RRF_K = 60                   # constante da Reciprocal Rank Fusion
FATOR_SOBRA = 5              # cada busca pede 5x mais resultados para sobrar textos diferentes apos agrupar repetidos
MMR_LAMBDA = 0.5             # peso da relevancia no MMR (1 = so relevancia); MMR desligado por padrao (D11)
MMR_CANDIDATOS = 100         # quantos resultados da fusao entram na diversificacao

# Reranker (cross-encoder): reordena os primeiros candidatos da busca hibrida (decisao D14)
RERANKERS = {
    "minilm": "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    "bge": "BAAI/bge-reranker-v2-m3",
}
RERANKER_PADRAO = "bge"      # melhor precisao na avaliacao (D14)
N_RERANK = 30                # quantos candidatos da fusao o reranker reavalia


# Modelo de linguagem (decisao D16). Provedor e modelo podem ser trocados por variavel de ambiente.
LLM_PROVEDOR = "gemini"
LLM_MODELO = "gemini-3.5-flash-lite"   # nivel gratuito com mais requisicoes por dia
LLM_TEMPERATURA = 0.2

# Geracao da resposta
K_EVIDENCIAS = 10                 # avaliacoes enviadas ao modelo como evidencia
PERIODO_BASE = ("2016-09", "2018-10")
