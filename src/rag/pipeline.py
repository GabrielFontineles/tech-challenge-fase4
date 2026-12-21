"""Fluxo completo do assistente: interpretar -> buscar -> responder (decisao D16).

1. O modelo de linguagem decide se a pergunta esta no escopo e extrai filtros e consulta.
   Fora do escopo, o assistente se abstem sem buscar nada.
2. A busca hibrida com reranker recupera as avaliacoes (D10 a D14).
3. O modelo responde citando as avaliacoes; citacoes invalidas sao removidas.
   Em perguntas de frequencia, tambem recebe a contagem de temas em todas as
   avaliacoes que atendem aos filtros (D17).
"""

from dataclasses import dataclass, field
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

    def perguntar(self, pergunta: str, k: int = K_EVIDENCIAS, filtros: Optional[Filtros] = None) -> Resultado:
        """filtros: se informados (por exemplo, escolhidos na interface), substituem os extraidos."""
        interp, extraidos = interpretar(pergunta, self.gerar_json, self.categorias)
        if not interp.no_escopo:
            return Resultado(pergunta, MENSAGEM_FORA_DO_ESCOPO, False, interp)

        filtros = filtros or extraidos
        evidencias = self.buscador.buscar(interp.consulta, k=k, filtros=filtros)
        tabela, total, contagem = None, 0, None
        if interp.frequencia:
            tabela, total = contar_temas(self.temas, filtros.mascara(self.buscador.docs),
                                         excluir=tipos_excluidos(filtros.nota_min, filtros.nota_max))
            contagem = formatar_contagem(tabela, total) if total else None
        saida = gerar_resposta(pergunta, evidencias, self.gerar_json, contagem=contagem)
        return Resultado(pergunta=pergunta, no_escopo=True, interpretacao=interp, filtros=filtros,
                         evidencias=evidencias, contagem_temas=tabela, total_contado=total, **saida)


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
