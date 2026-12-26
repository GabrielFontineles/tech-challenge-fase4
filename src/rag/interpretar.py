"""Interpretacao da pergunta pelo modelo de linguagem (decisoes D15 e D16).

Antes da busca, o modelo le a pergunta e devolve:
- se ela e sobre as avaliacoes dos clientes (escopo). E aqui que o sistema decide
  se abstem, porque a nota do reranker nao separa perguntas fora do escopo (D15);
- os filtros de metadados implicitos na pergunta (nota, entrega, categoria, estado, periodo);
- a consulta enviada a busca: a pergunta sem o periodo, que vira so filtro. A
  categoria fica na consulta, porque descreve o assunto (D14);
- se a pergunta e de frequencia ("o que e mais comum"), que usa os temas
  pre-calculados (D17).

Tudo o que o modelo devolve e conferido aqui: categorias e estados que nao existem
na base, notas fora de 1 a 5 e periodos invalidos sao descartados.
"""

import re
from typing import Literal, Optional, Sequence

from pydantic import BaseModel, Field

from src.config import PERIODO_BASE
from src.retrieval.retriever import Filtros

ESTADOS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB",
           "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]


class Interpretacao(BaseModel):
    no_escopo: bool = Field(description="true se a pergunta e sobre a experiencia dos clientes da loja")
    motivo: str = Field(description="uma frase explicando a decisao de escopo")
    consulta: str = Field(description="a pergunta reescrita para a busca, sem o periodo")
    frequencia: bool = Field(False, description="true se a pergunta pede o que e mais comum, ranking ou quantidade")
    nota_min: Optional[int] = Field(None, description="nota minima (1 a 5), so se a pergunta indicar")
    nota_max: Optional[int] = Field(None, description="nota maxima (1 a 5), so se a pergunta indicar")
    entrega: Optional[list[Literal["no_prazo", "atrasada", "nao_entregue"]]] = None
    categorias: Optional[list[str]] = Field(None, description="categorias da lista fornecida")
    estados: Optional[list[str]] = Field(None, description="siglas de estados")
    periodo_inicio: Optional[str] = Field(None, description="AAAA-MM")
    periodo_fim: Optional[str] = Field(None, description="AAAA-MM")


SISTEMA = """Você prepara perguntas para um sistema que busca avaliações escritas por clientes \
de uma loja online brasileira (Olist), feitas entre {inicio} e {fim}. Cada avaliação tem texto, \
nota de 1 a 5, categoria do produto, estado do cliente, mês da compra e situação da entrega.

Responda em JSON com:
1. no_escopo: true se a pergunta pode ser respondida com o que os clientes escreveram \
(experiência de compra, produtos, entrega, atendimento, preços, reclamações, elogios). \
false para qualquer outra coisa: conhecimentos gerais, previsões, conselhos, textos criativos, \
dados da empresa que os clientes não escreveriam (faturamento, telefone, número de vendas).
2. motivo: uma frase, em português correto.
3. consulta: a pergunta reescrita para a busca, em português correto, com acentos. Tire o \
período (datas, meses, anos), que vira filtro. Mantenha o assunto e a categoria do produto.
4. frequencia: true se a pergunta pede o que é mais comum ou frequente, um ranking, \
"principais", quantidade ou proporção ("quais as reclamações mais comuns", "quanto se reclama \
de atraso"). false para perguntas sobre o que os clientes dizem de um assunto e para pedidos de \
avaliações ou evidências que sustentem algo ("quais avaliações mostram...", "que evidências há de..."): \
esses pedem as avaliações mais relevantes da busca, não uma contagem.
5. Filtros, somente quando a pergunta indicar claramente:
- reclamações, problemas, críticas, insatisfação: nota_max 2. Elogios, satisfação: nota_min 4. \
Perguntas neutras ("o que dizem", "como avaliam"): sem filtro de nota.
- entrega: só quando a pergunta pedir a situação registrada do pedido ("pedidos que não foram \
entregues", "pedidos entregues com atraso"): "atrasada", "nao_entregue" ou "no_prazo". \
Reclamações e elogios sobre atraso, rapidez ou não recebimento NÃO usam este filtro: muitos \
clientes reclamam antes da entrega ou de pedidos registrados como entregues no prazo.
- categorias: use somente nomes desta lista: {categorias}.
- estados: siglas (SP, RJ, ...).
- periodo_inicio e periodo_fim no formato AAAA-MM, dentro de {inicio} a {fim}. \
"fim de 2017" = 2017-10 a 2017-12; "início de 2018" = 2018-01 a 2018-03; um ano inteiro = janeiro a dezembro.
Na dúvida, não filtre: um filtro errado esconde avaliações relevantes."""


def _nota(valor: Optional[int], padrao: int) -> int:
    return valor if valor is not None and 1 <= valor <= 5 else padrao


def _mes(valor: Optional[str]) -> Optional[str]:
    if not valor or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", valor):
        return None
    return min(max(valor, PERIODO_BASE[0]), PERIODO_BASE[1])


def para_filtros(i: Interpretacao, categorias_validas: Sequence[str]) -> Filtros:
    """Converte a interpretacao em Filtros, descartando valores invalidos."""
    nota_min, nota_max = _nota(i.nota_min, 1), _nota(i.nota_max, 5)
    if nota_min > nota_max:
        nota_min, nota_max = 1, 5
    validas = set(categorias_validas)
    categorias = [c for c in (i.categorias or []) if c in validas] or None
    estados = [e.upper() for e in (i.estados or []) if e.upper() in ESTADOS] or None
    inicio, fim = _mes(i.periodo_inicio), _mes(i.periodo_fim)
    if inicio and fim and inicio > fim:
        inicio, fim = None, None
    return Filtros(nota_min=nota_min, nota_max=nota_max, entrega=i.entrega or None,
                   categorias=categorias, estados=estados, periodo_inicio=inicio, periodo_fim=fim)


def interpretar(pergunta: str, gerar_json, categorias_validas: Sequence[str]) -> tuple[Interpretacao, Filtros]:
    sistema = SISTEMA.format(inicio=PERIODO_BASE[0], fim=PERIODO_BASE[1],
                             categorias=", ".join(sorted(categorias_validas)))
    i = gerar_json(sistema, pergunta, Interpretacao)
    if not i.consulta.strip():
        i.consulta = pergunta
    return i, para_filtros(i, categorias_validas)
