"""Fluxo completo do assistente: interpretar -> buscar -> responder (decisao D16).

1. O modelo de linguagem decide se a pergunta esta no escopo e extrai filtros e consulta.
   Fora do escopo, o assistente se abstem sem buscar nada.
2. A busca hibrida com reranker recupera as avaliacoes (D10 a D14).
3. O modelo responde citando as avaliacoes; citacoes invalidas sao removidas.
   Em perguntas de frequencia, tambem recebe a contagem de temas em todas as
   avaliacoes que atendem aos filtros (D17), e os exemplos passam a ser
   avaliacoes de cada tema mais frequente, em vez do resultado da busca (D19).
"""

from dataclasses import dataclass, field, replace
from typing import Optional

import pandas as pd

from src.config import K_EVIDENCIAS
from src.knowledge_base.temas import contar_temas, formatar_contagem, marcar_temas, tipos_excluidos
from src.rag.interpretar import Interpretacao, interpretar
from src.rag.responder import gerar_resposta
from src.retrieval.retriever import Filtros, sem_acento

MENSAGEM_FORA_DO_ESCOPO = ("Só consigo responder perguntas sobre o que os clientes escreveram nas "
                           "avaliações da loja (produtos, entrega, atendimento, preços...).")


@dataclass
class Resultado:
    pergunta: str
    resposta: str
    no_escopo: bool
    interpretacao: Optional[Interpretacao] = None
    filtros: Optional[Filtros] = None
    evidencias: pd.DataFrame = field(default_factory=pd.DataFrame)
    citadas: list = field(default_factory=list)
    numeros_citados: list = field(default_factory=list)
    citacoes_invalidas: int = 0
    sem_evidencia: bool = False
    evidencia_fraca: bool = False
    maior_nota_reranker: Optional[float] = None
    contagem_temas: Optional[pd.DataFrame] = None     # so em perguntas de frequencia
    total_contado: int = 0


class Assistente:
    def __init__(self, buscador=None, gerar_json=None):
        if buscador is None:
            from src.retrieval.retriever import Buscador
            buscador = Buscador()
        if gerar_json is None:
            from src.llm.cliente import criar_cliente
            gerar_json = criar_cliente()
        self.buscador = buscador
        self.gerar_json = gerar_json
        self.categorias = sorted(buscador.docs["categoria"].dropna().unique())
        # mesma normalizacao do criterio da avaliacao (D12); feito uma vez, ~2 s
        self.temas = marcar_temas(buscador.docs["texto"].map(sem_acento))

    def perguntar(self, pergunta: str, k: int = K_EVIDENCIAS, filtros: Optional[Filtros] = None,
                  ajustes: Optional[dict] = None) -> Resultado:
        """filtros: substituem por completo os extraidos da pergunta.
        ajustes: trocam so alguns campos dos filtros extraidos (por exemplo, a categoria
        escolhida na interface), mantendo os demais, como a nota de uma reclamacao."""
        interp, extraidos = interpretar(pergunta, self.gerar_json, self.categorias)
        if not interp.no_escopo:
            return Resultado(pergunta, MENSAGEM_FORA_DO_ESCOPO, False, interp)

        filtros = filtros or (replace(extraidos, **ajustes) if ajustes else extraidos)
        tabela, total, contagem = None, 0, None
        if interp.frequencia:
            mascara = filtros.mascara(self.buscador.docs)
            tabela, total = contar_temas(self.temas, mascara,
                                         excluir=tipos_excluidos(filtros.nota_min, filtros.nota_max))
            contagem = formatar_contagem(tabela, total) if total else None
        evidencias = exemplos_por_tema(self.buscador.docs, self.temas, mascara, tabela, k=k) if contagem else None
        if evidencias is None or evidencias.empty:
            evidencias = self.buscador.buscar(interp.consulta, k=k, filtros=filtros)
        saida = gerar_resposta(pergunta, evidencias, self.gerar_json, contagem=contagem)
        return Resultado(pergunta=pergunta, no_escopo=True, interpretacao=interp, filtros=filtros,
                         evidencias=evidencias, contagem_temas=tabela, total_contado=total, **saida)


COLUNAS_EVIDENCIA = ["review_id", "texto", "review_score", "categoria", "customer_state", "ano_mes", "entrega"]


def exemplos_por_tema(docs: pd.DataFrame, temas: pd.DataFrame, mascara, tabela: pd.DataFrame,
                      k: int = K_EVIDENCIAS, por_tema: int = 2, min_palavras: int = 6) -> pd.DataFrame:
    """Exemplos para perguntas de frequencia: `por_tema` avaliacoes de cada tema mais
    frequente, sorteadas (semente fixa) entre as que atendem aos filtros e tem ao menos
    `min_palavras` palavras. Assim cada tema da contagem tem exemplos que de fato o
    mencionam, o que a busca por "reclamacoes mais comuns" nao garante (D19)."""
    mascara = pd.Series(mascara, index=docs.index).astype(bool)
    palavras = docs["texto"].str.split().str.len()
    n_temas = temas.sum(axis=1)       # avaliacoes com menos temas sao exemplos menos ambiguos
    escolhidos, de_qual_tema, textos = [], [], set()
    for tema in tabela.loc[tabela["tema"] != "sem_tema", "tema"]:
        candidatos = docs[mascara & temas[tema] & (palavras >= min_palavras)]
        candidatos = candidatos[~candidatos["texto"].str.lower().isin(textos)]
        candidatos = candidatos.drop_duplicates(subset="texto")
        if len(candidatos):
            # prefere quem menciona so este tema (ou o menor numero de temas): "chegou so
            # um dos produtos" tambem casa com "nao recebido", mas e exemplo de entrega incompleta
            menos = n_temas.loc[candidatos.index]
            unicos = candidatos[menos == menos.min()]
            if len(unicos) >= por_tema:
                candidatos = unicos
        amostra = candidatos.sample(min(por_tema, len(candidatos)), random_state=0) if len(candidatos) else candidatos
        for i, r in amostra.iterrows():
            if i not in escolhidos:
                escolhidos.append(i)
                de_qual_tema.append(tema)
                textos.add(r["texto"].lower())
        if len(escolhidos) >= k:
            break
    resultado = docs.loc[escolhidos[:k], COLUNAS_EVIDENCIA].reset_index(drop=True)
    resultado["tema_exemplo"] = de_qual_tema[:k]
    return resultado


def filtros_legiveis(f: Filtros) -> str:
    partes = []
    if f.nota_min > 1 or f.nota_max < 5:
        partes.append(f"nota {f.nota_min}-{f.nota_max}")
    for nome, valor in [("entrega", f.entrega), ("categoria", f.categorias), ("estado", f.estados)]:
        if valor:
            partes.append(f"{nome}: {', '.join(valor)}")
    if f.periodo_inicio or f.periodo_fim:
        partes.append(f"periodo: {f.periodo_inicio or '...'} a {f.periodo_fim or '...'}")
    return "; ".join(partes) or "nenhum"
