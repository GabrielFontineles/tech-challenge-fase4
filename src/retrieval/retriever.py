"""
Busca hibrida - Tech Challenge Fase 4

Combina duas buscas sobre as avaliacoes e funde os resultados:
- semantica: embeddings multilingual-e5-base no ChromaDB (entende sinonimos e
  parafrases, mas mal distingue polaridade; decisao D8);
- lexical: BM25 sobre o texto sem acentos (acha termos exatos como "nao recebi",
  escritos com ou sem acento).

A fusao usa Reciprocal Rank Fusion (RRF), que soma 1 / (k + posicao) de cada
lista. So a posicao importa, entao as escalas diferentes das duas buscas
(similaridade de cosseno e pontuacao BM25) nao precisam ser calibradas.

Os mesmos filtros de metadados (nota, situacao da entrega, categoria, estado e
periodo) sao aplicados nas duas buscas. Textos identicos sao agrupados dentro
de cada busca, antes da fusao, com a contagem de quantas avaliacoes tem aquele
texto (decisao D6).

Opcionalmente, um reranker (cross-encoder) le a pergunta e cada um dos primeiros
candidatos juntos e reordena pela relevancia (decisao D14). O MMR, que
diversifica o resultado, esta implementado mas desligado (decisoes D11 e D13).
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi

from src.config import (CANDIDATOS_POR_BUSCA, CHROMA_DIR, COLECAO, DOCS_PATH, FATOR_SOBRA,
                        MMR_CANDIDATOS, MMR_LAMBDA, MODELO_EMBEDDINGS, N_RERANK,
                        RERANKER_PADRAO, RERANKERS, RRF_K)

_PALAVRA = re.compile(r"[a-z0-9]+")


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def tokenizar(texto: str) -> list[str]:
    """Tokens para o BM25: minusculas, sem acento. Palavras como "nao" ficam."""
    return _PALAVRA.findall(sem_acento(texto))


def situacao_entrega(valor) -> str:
    if pd.isna(valor):
        return "nao_entregue"
    return "atrasada" if bool(valor) else "no_prazo"


def ano_mes_num(ano_mes: str) -> int:
    return int(ano_mes.replace("-", ""))


@dataclass
class Filtros:
    """Filtros de metadados. Campos vazios nao filtram."""
    nota_min: int = 1
    nota_max: int = 5
    entrega: Optional[Sequence[str]] = None      # "no_prazo", "atrasada", "nao_entregue"
    categorias: Optional[Sequence[str]] = None
    estados: Optional[Sequence[str]] = None
    periodo_inicio: Optional[str] = None         # "AAAA-MM"
    periodo_fim: Optional[str] = None

    def para_chroma(self) -> Optional[dict]:
        condicoes = []
        if self.nota_min > 1:
            condicoes.append({"review_score": {"$gte": self.nota_min}})
        if self.nota_max < 5:
            condicoes.append({"review_score": {"$lte": self.nota_max}})
        if self.entrega:
            condicoes.append({"entrega": {"$in": list(self.entrega)}})
        if self.categorias:
            condicoes.append({"categoria": {"$in": list(self.categorias)}})
        if self.estados:
            condicoes.append({"estado": {"$in": list(self.estados)}})
        if self.periodo_inicio:
            condicoes.append({"ano_mes_num": {"$gte": ano_mes_num(self.periodo_inicio)}})
        if self.periodo_fim:
            condicoes.append({"ano_mes_num": {"$lte": ano_mes_num(self.periodo_fim)}})
        if not condicoes:
            return None
        return condicoes[0] if len(condicoes) == 1 else {"$and": condicoes}

    def mascara(self, docs: pd.DataFrame) -> np.ndarray:
        m = docs["review_score"].between(self.nota_min, self.nota_max)
        if self.entrega:
            m &= docs["entrega"].isin(self.entrega)
        if self.categorias:
            m &= docs["categoria"].isin(self.categorias)
        if self.estados:
            m &= docs["customer_state"].isin(self.estados)
        if self.periodo_inicio:
            m &= docs["ano_mes"] >= self.periodo_inicio
        if self.periodo_fim:
            m &= docs["ano_mes"] <= self.periodo_fim
        return m.to_numpy()


def mmr(relevancia: np.ndarray, vetores: np.ndarray, k: int, lambda_: float = MMR_LAMBDA) -> list[int]:
    """Maximal Marginal Relevance: a cada passo escolhe o candidato que maximiza
    lambda * relevancia - (1 - lambda) * maior similaridade com os ja escolhidos.
    Os vetores devem estar normalizados. Devolve os indices escolhidos, em ordem."""
    k = min(k, len(relevancia))
    if k == 0:
        return []
    similaridade = vetores @ vetores.T
    # Os embeddings E5 ficam numa faixa estreita de similaridade (D8). Reescalar para
    # 0-1 dentro dos candidatos faz a penalidade de redundancia ter peso real.
    fora_da_diagonal = similaridade[~np.eye(len(similaridade), dtype=bool)]
    if fora_da_diagonal.size and fora_da_diagonal.max() > fora_da_diagonal.min():
        minimo, maximo = fora_da_diagonal.min(), fora_da_diagonal.max()
        similaridade = (similaridade - minimo) / (maximo - minimo)
    escolhidos = [int(np.argmax(relevancia))]
    restantes = set(range(len(relevancia))) - set(escolhidos)
    while len(escolhidos) < k:
        candidatos = np.array(sorted(restantes))
        redundancia = similaridade[np.ix_(candidatos, escolhidos)].max(axis=1)
        pontos = lambda_ * relevancia[candidatos] - (1 - lambda_) * redundancia
        melhor = int(candidatos[np.argmax(pontos)])
        escolhidos.append(melhor)
        restantes.remove(melhor)
    return escolhidos


def fundir_rrf(listas: dict[str, list[str]], k: int = RRF_K) -> pd.DataFrame:
    """Reciprocal Rank Fusion. Recebe {nome_da_busca: [ids em ordem]}."""
    pontos, posicoes = {}, {}
    for nome, ids in listas.items():
        for posicao, doc_id in enumerate(ids, start=1):
            pontos[doc_id] = pontos.get(doc_id, 0.0) + 1.0 / (k + posicao)
            posicoes.setdefault(doc_id, {})[f"rank_{nome}"] = posicao
    fusao = pd.DataFrame([{"review_id": d, "score_rrf": p, **posicoes[d]} for d, p in pontos.items()])
    if fusao.empty:
        return pd.DataFrame(columns=["review_id", "score_rrf"])
    return fusao.sort_values(["score_rrf", "review_id"], ascending=[False, True]).reset_index(drop=True)


class Buscador:
    def __init__(self, docs: Optional[pd.DataFrame] = None, colecao=None,
                 codificar: Optional[Callable[[str], np.ndarray]] = None,
                 rerankers: Optional[dict] = None, reranker_padrao: Optional[str] = RERANKER_PADRAO):
        docs = pd.read_parquet(DOCS_PATH) if docs is None else docs
        self.docs = docs.reset_index(drop=True).copy()
        self.docs["entrega"] = self.docs["entrega_atrasada"].map(situacao_entrega)
        self.docs["texto_norm"] = self.docs["texto"].map(lambda t: " ".join(tokenizar(t)))
        self._posicao = pd.Series(range(len(self.docs)), index=self.docs["review_id"])

        self.bm25 = BM25Okapi([t.split() for t in self.docs["texto_norm"]])
        self.colecao = colecao if colecao is not None else self._abrir_chroma()
        self.codificar = codificar if codificar is not None else self._carregar_modelo()
        # Rerankers carregados sob demanda: {nome: funcao(lista de pares) -> notas}
        self.rerankers = dict(rerankers or {})
        self.reranker_padrao = reranker_padrao

    @staticmethod
    def _abrir_chroma():
        import chromadb
        return chromadb.PersistentClient(path=str(CHROMA_DIR)).get_collection(COLECAO)

    @staticmethod
    def _carregar_modelo():
        from sentence_transformers import SentenceTransformer
        modelo = SentenceTransformer(MODELO_EMBEDDINGS)
        return lambda pergunta: modelo.encode(f"query: {pergunta}", normalize_embeddings=True)

    def _representantes(self, mascara: np.ndarray) -> pd.Series:
        """Avaliacao que representa cada texto entre as que passam nos filtros.
        As duas buscas usam o mesmo representante, para que um texto repetido
        some pontos das duas listas na fusao."""
        filtrados = self.docs.loc[mascara, ["review_id", "texto_norm"]]
        primeira = filtrados.drop_duplicates("texto_norm").set_index("texto_norm")["review_id"]
        return pd.Series(filtrados["texto_norm"].map(primeira).to_numpy(), index=filtrados["review_id"])

    @staticmethod
    def _textos_unicos(resultado: pd.DataFrame, representantes: pd.Series, n: int) -> pd.DataFrame:
        """Troca cada avaliacao pelo representante do seu texto, mantem a primeira
        ocorrencia de cada texto e corta em n."""
        resultado = resultado.assign(review_id=representantes[resultado["review_id"]].to_numpy())
        return resultado.drop_duplicates("review_id").head(n).reset_index(drop=True)

    def pontuar_reranker(self, nome: str, pergunta: str, textos: list[str]) -> np.ndarray:
        if nome not in self.rerankers:
            if nome not in RERANKERS:
                raise ValueError(f"reranker desconhecido: {nome}")
            from sentence_transformers import CrossEncoder
            modelo = CrossEncoder(RERANKERS[nome])
            self.rerankers[nome] = lambda pares: modelo.predict(pares, batch_size=32)
        return np.asarray(self.rerankers[nome]([(pergunta, t) for t in textos]), dtype=float)

    def busca_semantica(self, pergunta: str, filtros: Filtros, n: int, total: int,
                        representantes: pd.Series) -> pd.DataFrame:
        vetor = np.asarray(self.codificar(pergunta), dtype=np.float32)
        r = self.colecao.query(query_embeddings=[vetor.tolist()], n_results=min(n * FATOR_SOBRA, total),
                               where=filtros.para_chroma(), include=["distances"])
        resultado = pd.DataFrame({"review_id": r["ids"][0],
                                  "sim_semantica": 1.0 - np.asarray(r["distances"][0], dtype=float)})
        return self._textos_unicos(resultado, representantes, n)

    def busca_lexical(self, pergunta: str, mascara: np.ndarray, n: int,
                      representantes: pd.Series) -> pd.DataFrame:
        pontos = self.bm25.get_scores(tokenizar(pergunta))
        pontos = np.where(mascara, pontos, 0.0)
        melhores = np.argsort(-pontos, kind="stable")[:n * FATOR_SOBRA]
        melhores = melhores[pontos[melhores] > 0]
        resultado = pd.DataFrame({"review_id": self.docs["review_id"].to_numpy()[melhores],
                                  "score_bm25": pontos[melhores]})
        return self._textos_unicos(resultado, representantes, n)

    def vetores(self, ids: list[str]) -> np.ndarray:
        r = self.colecao.get(ids=list(ids), include=["embeddings"])
        por_id = dict(zip(r["ids"], r["embeddings"]))
        return np.asarray([por_id[i] for i in ids], dtype=np.float32)

    def buscar(self, pergunta: str, k: int = 10, filtros: Optional[Filtros] = None,
               n_candidatos: int = CANDIDATOS_POR_BUSCA, diversificar: bool = False,
               modo: str = "hibrida", lambda_mmr: float = MMR_LAMBDA,
               reranker: Optional[str] = "padrao", n_rerank: int = N_RERANK) -> pd.DataFrame:
        """modo: "hibrida" (padrao), "semantica" ou "lexical" (BM25), para comparacao.
        reranker: nome em config.RERANKERS para reordenar os n_rerank primeiros, None para
        desligar, ou "padrao" para usar o reranker padrao do buscador (config.RERANKER_PADRAO)."""
        if reranker == "padrao":
            reranker = self.reranker_padrao
        if modo not in ("hibrida", "semantica", "lexical"):
            raise ValueError(f"modo invalido: {modo}")
        filtros = filtros or Filtros()
        mascara = filtros.mascara(self.docs)
        if not mascara.any():
            return pd.DataFrame()
        n = int(min(n_candidatos, mascara.sum()))

        representantes = self._representantes(mascara)
        semantica = self.busca_semantica(pergunta, filtros, n, int(mascara.sum()), representantes)
        lexical = self.busca_lexical(pergunta, mascara, n, representantes)
        listas = {"semantico": semantica["review_id"].tolist(), "bm25": lexical["review_id"].tolist()}
        if modo == "semantica":
            listas.pop("bm25")
        elif modo == "lexical":
            listas.pop("semantico")
        fusao = fundir_rrf(listas)
        fusao = fusao.merge(semantica, on="review_id", how="left").merge(lexical, on="review_id", how="left")
        for coluna in ["rank_semantico", "rank_bm25"]:   # uma das buscas pode nao ter achado nada
            if coluna not in fusao:
                fusao[coluna] = np.nan

        colunas = ["review_id", "texto", "review_score", "categoria", "customer_state", "ano_mes",
                   "entrega", "dias_atraso", "texto_norm"]
        fusao = fusao.merge(self.docs[colunas], on="review_id", how="left")

        contagem = self.docs.loc[mascara, "texto_norm"].value_counts()
        fusao["n_textos_iguais"] = fusao["texto_norm"].map(contagem).fillna(1).astype(int)
        fusao = fusao.drop(columns="texto_norm")
        fusao["posicao_fusao"] = np.arange(1, len(fusao) + 1)

        if reranker:
            candidatos = fusao.head(n_rerank).copy()
            candidatos["score_reranker"] = self.pontuar_reranker(reranker, pergunta, candidatos["texto"].tolist())
            fusao = candidatos.sort_values(["score_reranker", "posicao_fusao"],
                                           ascending=[False, True]).reset_index(drop=True)

        if diversificar and len(fusao) > k:
            candidatos = fusao.head(MMR_CANDIDATOS)
            relevancia = (candidatos["score_rrf"] / candidatos["score_rrf"].max()).to_numpy()
            ordem = mmr(relevancia, self.vetores(candidatos["review_id"].tolist()), k, lambda_mmr)
            return candidatos.iloc[ordem].reset_index(drop=True)
        return fusao.head(k).reset_index(drop=True)
