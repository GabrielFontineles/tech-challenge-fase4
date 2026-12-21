"""Geracao da resposta com citacoes (decisao D16).

O modelo recebe a pergunta e as avaliacoes recuperadas, numeradas de [1] a [k], e
responde citando os numeros. Numeros sao mais confiaveis que os IDs de 32
caracteres; depois da geracao, cada numero citado e trocado pelo review_id. Citacoes
a numeros que nao existem sao removidas e contadas.

As avaliacoes sao uma amostra de quem escreveu, e quem escreve e mais insatisfeito
(D1). Por isso o modelo e instruido a nao dar porcentagens nem dizer o que "a
maioria" pensa: a resposta descreve o que aparece nas evidencias.
"""

import re

import pandas as pd
from pydantic import BaseModel, Field


class RespostaModelo(BaseModel):
    resposta: str = Field(description="resposta em portugues, com citacoes no formato [n]")
    sem_evidencia: bool = Field(description="true se as avaliacoes nao respondem a pergunta")


SISTEMA = """Voce e um analista de experiencia do cliente. Responda a pergunta usando \
somente as avaliacoes de clientes fornecidas, numeradas como [1], [2], ...

Regras:
- Toda afirmacao sobre o que os clientes dizem deve citar as avaliacoes que a sustentam, \
no formato [n] ou [n, m]. Nao cite numeros que nao estao na lista.
- Agrupe as avaliacoes em temas e comece pelos temas com mais avaliacoes. Pode citar trechos curtos.
- Nao invente fatos, nao use conhecimento externo e nao de porcentagens nem diga "a maioria": \
as avaliacoes sao uma amostra, nao o total de clientes.
- Se as avaliacoes nao respondem a pergunta, diga isso em uma frase e marque sem_evidencia = true.
- Seja direto: de 3 a 8 frases, em portugues."""

def formatar_evidencias(resultados: pd.DataFrame) -> str:
    linhas = []
    for n, r in enumerate(resultados.itertuples(index=False), start=1):
        categoria = r.categoria if isinstance(r.categoria, str) else "sem categoria"
        linhas.append(f"[{n}] nota {r.review_score} | {categoria} | {r.customer_state} | "
                      f"{r.ano_mes} | entrega: {r.entrega}\n{r.texto}")
    return "\n\n".join(linhas)


def extrair_citacoes(texto: str, n_evidencias: int) -> tuple[str, list[int], int]:
    """Devolve o texto sem citacoes invalidas, os numeros validos citados e quantas invalidas havia."""
    validos, invalidos = [], 0

    def trocar(m: re.Match) -> str:
        nonlocal invalidos
        numeros = [int(x) for x in re.findall(r"\d+", m.group(0))]
        bons = [x for x in numeros if 1 <= x <= n_evidencias]
        invalidos += len(numeros) - len(bons)
        validos.extend(x for x in bons if x not in validos)
        return f"[{', '.join(map(str, bons))}]" if bons else ""

    limpo = re.sub(r"\[\s*\d+(?:\s*[,;]\s*\d+)*\s*\]", trocar, texto)
    limpo = re.sub(r" +([.,;:])", r"\1", re.sub(r" {2,}", " ", limpo)).strip()
    return limpo, validos, invalidos


def gerar_resposta(pergunta: str, resultados: pd.DataFrame, gerar_json) -> dict:
    if resultados.empty:
        return {"resposta": "Não encontrei avaliações com esses filtros.", "citadas": [],
                "citacoes_invalidas": 0, "sem_evidencia": True, "evidencia_fraca": True}

    usuario = f"Pergunta: {pergunta}\n\nAvaliacoes:\n\n{formatar_evidencias(resultados)}"
    saida = gerar_json(SISTEMA, usuario, RespostaModelo)
    texto, citadas, invalidas = extrair_citacoes(saida.resposta, len(resultados))

    # A nota do reranker e guardada para a avaliacao, mas nao decide o aviso: perguntas
    # amplas tem nota baixa mesmo com boas evidencias (D15, D16). O aviso vem do modelo.
    maior = resultados["score_reranker"].max() if "score_reranker" in resultados else None
    ids = resultados["review_id"].tolist()
    return {"resposta": texto, "citadas": [ids[n - 1] for n in citadas], "numeros_citados": citadas,
            "citacoes_invalidas": invalidas, "sem_evidencia": saida.sem_evidencia,
            "evidencia_fraca": saida.sem_evidencia, "maior_nota_reranker": maior}
