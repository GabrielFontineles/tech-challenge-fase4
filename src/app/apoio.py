"""Funcoes de apoio do app Streamlit (decisao D19): sem Streamlit aqui, para testar."""

import re
from typing import Optional, Sequence

import pandas as pd


EXEMPLOS = [
    "Quais são as reclamações mais comuns?",
    "O que os clientes reclamaram da entrega no fim de 2017?",
    "O que os clientes de cama, mesa e banho mais elogiam?",
    "Há reclamações de pedidos que chegaram incompletos?",
    "O que os clientes acham do valor do frete?",
    "Qual é a capital da França?",
]

ENTREGAS = {"no_prazo": "No prazo", "atrasada": "Atrasada", "nao_entregue": "Não entregue"}


def montar_ajustes(nota: tuple[int, int], entregas: Sequence[str], categorias: Sequence[str],
                   estados: Sequence[str], periodo: Optional[tuple[str, str]] = None) -> dict:
    """Campos de filtro escolhidos a mao na interface. So entram os que foram mexidos:
    os demais continuam como o assistente extraiu da pergunta (por exemplo, a nota de
    uma pergunta sobre reclamacoes)."""
    ajustes = {}
    if tuple(nota) != (1, 5):
        ajustes.update(nota_min=int(nota[0]), nota_max=int(nota[1]))
    if entregas:
        ajustes["entrega"] = list(entregas)
    if categorias:
        ajustes["categorias"] = list(categorias)
    if estados:
        ajustes["estados"] = list(estados)
    if periodo:
        ajustes.update(periodo_inicio=periodo[0], periodo_fim=periodo[1])
    return ajustes


def meses(inicio: str, fim: str) -> list[str]:
    return [p.strftime("%Y-%m") for p in pd.period_range(inicio, fim, freq="M")]


def destacar_citacoes(texto: str) -> str:
    """[1, 2] vira **[1, 2]** no markdown, para as citacoes saltarem aos olhos."""
    return re.sub(r"(\[\d+(?:,\s*\d+)*\])", r"**\1**", texto)


def nome_categoria(categoria) -> str:
    return categoria.replace("_", " ") if isinstance(categoria, str) else "sem categoria"


def estrelas(nota: int) -> str:
    return f"nota {int(nota)} " + "★" * int(nota)


def cartoes(evidencias: pd.DataFrame, numeros_citados: Sequence[int]) -> tuple[list[dict], list[dict]]:
    """Separa as avaliacoes recuperadas em citadas (na ordem dos numeros) e nao citadas."""
    todos = []
    for n, r in enumerate(evidencias.itertuples(index=False), start=1):
        todos.append({
            "numero": n, "nota": int(r.review_score), "estrelas": estrelas(r.review_score),
            "categoria": nome_categoria(r.categoria), "estado": r.customer_state, "mes": r.ano_mes,
            "entrega": ENTREGAS.get(r.entrega, r.entrega), "texto": r.texto, "review_id": r.review_id,
            "tema": getattr(r, "tema_exemplo", None),
        })
    citados = set(numeros_citados)
    return [c for c in todos if c["numero"] in citados], [c for c in todos if c["numero"] not in citados]


def tabela_temas(contagem: pd.DataFrame, limite: int = 10) -> pd.DataFrame:
    """Tabela de temas para exibir: rotulo, avaliacoes e percentual, sem a linha 'sem tema'."""
    t = contagem[contagem["tema"] != "sem_tema"].head(limite)
    return t[["rotulo", "avaliacoes", "percentual"]].rename(
        columns={"rotulo": "Tema", "avaliacoes": "Avaliações", "percentual": "%"}).reset_index(drop=True)
