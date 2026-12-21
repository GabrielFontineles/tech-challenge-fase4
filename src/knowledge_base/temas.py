"""Temas pre-calculados para perguntas de frequencia (decisao D17).

Dez avaliacoes recuperadas servem de exemplo, mas nao para contar. Para perguntas
como "quais as reclamacoes mais comuns?", cada avaliacao da base e marcada com os
temas que menciona, usando os mesmos padroes de texto da avaliacao da busca (D12),
e as contagens sao feitas sobre todas as avaliacoes que atendem aos filtros.

Limites, que a resposta deve deixar claros:
- os padroes sao palavras-chave: acham a maioria das mencoes, mas nao todas, e
  algumas marcacoes sao falsas (precisao estimada por amostra na D17);
- a base so tem quem escreveu, e quem escreve e mais insatisfeito (D1).
"""

import re

import pandas as pd

# nome: (rotulo, tipo, padrao sobre o texto em minusculas e sem acento)
TEMAS = {
    "nao_recebido": ("Pedido não recebido", "reclamacao",
                     r"\bnao (recebi|chegou|foi entregue|veio|recebemos)|\bnunca (chegou|recebi)|ainda nao (recebi|chegou)|\bsem receber|nao recebimento"),
    "atraso": ("Atraso na entrega", "reclamacao",
               r"atras|demor|fora do prazo|passou do prazo|prazo (vencido|expirou|acabou)|ainda nao chegou|depois do prazo|(nao|nunca) (cumpr|entreg)\w*( \w+){0,3} (o |os |no |nos |dentro do )?prazo"),
    "entrega_parcial": ("Entrega incompleta", "reclamacao",
                        r"(recebi|chegou|veio|entregaram) (apenas|so|somente)|faltou|faltando|falta (um|uma|o|a|\d)|incomplet|nao (veio|vieram) (o |a |os |as |um |uma )?(outro|outra|segundo|restante|resto)|um dos (produtos|itens)"),
    "produto_errado": ("Produto errado ou diferente do anúncio", "reclamacao",
                       r"(produto|item|pedido) (errado|trocado|diferente)|(veio|recebi|mandaram|enviaram|entregaram) (o )?(produto )?(errado|outro|outra|diferente)|nao (e|era) o (que|mesmo) (comprei|pedi)|diferente do (anuncio|anunciado|pedido|que comprei)"),
    "defeito": ("Defeito ou produto danificado", "reclamacao",
                r"defeito|quebrad|danificad|nao funciona|parou de funcionar|avariad|estragad|rachad|amassad|veio com problema"),
    "qualidade_ruim": ("Qualidade ruim", "reclamacao",
                       r"(pessima|baixa|ma|horrivel|ruim) qualidade|qualidade (ruim|pessima|baixa|inferior|duvidosa)|material (ruim|fraco|fragil|vagabundo)|fragil|vagabund|falsificad"),
    "reembolso": ("Reembolso, devolução ou cancelamento", "reclamacao",
                  r"reembols|estorn|devolu|devolver|dinheiro de volta|ressarc|cancel"),
    "qualidade_boa": ("Boa qualidade", "elogio",
                      r"(boa|otima|excelente|alta|bela|muito boa) qualidade|qualidade (boa|otima|excelente|perfeita|muito boa|superior)|(produto|material) (de qualidade|excelente|muito bom|otimo)|bem acabad|produtos? de (otima |boa |excelente |muita |alta )?qualidade"),
    "rapidez": ("Entrega rápida", "elogio",
                r"(entrega|chegou|entregue) (rapid|super rapid|muito rapid|antes)|antes do prazo|rapidez|bem antes|super rapido|chegou rapido"),
    "recomendacao": ("Recomenda a loja ou o produto", "elogio", r"recomendo|recomendaria|indico"),
    "atendimento": ("Atendimento e contato", "assunto",
                    r"atendimento|\bsac\b|contato|nao (me )?respond|sem resposta|ninguem (me )?(responde|retorn|entrou)|e-?mail|reclame aqui|suporte"),
    "transportadora": ("Correios e transportadora", "assunto",
                       r"correio|transportador|entregador|motoboy|sedex|carteiro"),
    "preco": ("Preço e custo-benefício", "assunto", r"preco|barato|caro|custo.beneficio|vale a pena|em conta"),
    "embalagem": ("Embalagem", "assunto",
                  r"embalag|embalad|caixa (amassada|rasgada|danificada|aberta|violada)|pacote"),
    "tamanho": ("Tamanho e medidas", "assunto",
                r"tamanho|pequen|grande demais|menor (que|do que)|maior (que|do que)|medida|nao serv"),
    "troca": ("Troca", "assunto", r"\btroca|\btrocar"),
    "nota_fiscal": ("Nota fiscal", "assunto", r"nota fiscal|\bnfe?\b|danfe|cupom fiscal"),
    "original": ("Originalidade (falsificado, réplica)", "assunto", r"falsific|\boriginal\b|replica|pirata"),
    "frete": ("Frete", "assunto", r"frete"),
}


def marcar_temas(textos_norm: pd.Series) -> pd.DataFrame:
    """Uma coluna booleana por tema. Recebe textos em minusculas e sem acento."""
    marcas = {}
    for nome, (_, _, padrao) in TEMAS.items():
        busca = re.compile(padrao).search
        marcas[nome] = textos_norm.map(lambda t: bool(busca(t))).astype(bool)
    return pd.DataFrame(marcas, index=textos_norm.index)


def tipos_excluidos(nota_min: int, nota_max: int) -> set[str]:
    """Elogios nao entram na contagem de avaliacoes negativas, nem reclamacoes nas positivas.

    Sem isso, "nao recomendo" conta como "recomenda" entre as reclamacoes (D17).
    """
    if nota_max <= 2:
        return {"elogio"}
    if nota_min >= 4:
        return {"reclamacao"}
    return set()


def contar_temas(marcas: pd.DataFrame, mascara=None, minimo: int = 1,
                 excluir: set[str] = frozenset()) -> tuple[pd.DataFrame, int]:
    """Conta os temas nas avaliacoes selecionadas pela mascara.

    Devolve a tabela (tema, rotulo, tipo, avaliacoes, percentual), em ordem
    decrescente, com uma linha final para as avaliacoes sem tema identificado, e o
    total de avaliacoes consideradas.
    """
    selecao = marcas if mascara is None else marcas[mascara]
    selecao = selecao[[t for t in selecao.columns if TEMAS[t][1] not in excluir]]
    total = len(selecao)
    if total == 0:
        return pd.DataFrame(columns=["tema", "rotulo", "tipo", "avaliacoes", "percentual"]), 0
    contagem = selecao.sum()
    tabela = pd.DataFrame({
        "tema": contagem.index,
        "rotulo": [TEMAS[t][0] for t in contagem.index],
        "tipo": [TEMAS[t][1] for t in contagem.index],
        "avaliacoes": contagem.to_numpy(),
    })
    tabela = tabela[tabela["avaliacoes"] >= minimo].sort_values("avaliacoes", ascending=False)
    sem_tema = int((~selecao.any(axis=1)).sum())
    tabela = pd.concat([tabela, pd.DataFrame([{"tema": "sem_tema", "rotulo": "Nenhum tema identificado",
                                                "tipo": "-", "avaliacoes": sem_tema}])], ignore_index=True)
    tabela["percentual"] = (100 * tabela["avaliacoes"] / total).round(1)
    return tabela.reset_index(drop=True), total


def _pct(valor: float) -> str:
    return f"{valor:.1f}%".replace(".", ",")


def formatar_contagem(tabela: pd.DataFrame, total: int, limite: int = 12) -> str:
    """Texto da tabela para o modelo de linguagem (uma avaliacao pode ter varios temas)."""
    linhas = [f"Contagem de temas em {total} avaliações com texto que atendem aos filtros "
              f"(uma avaliação pode ter mais de um tema):"]
    corpo = tabela[tabela["tema"] != "sem_tema"].head(limite)
    for r in corpo.itertuples(index=False):
        linhas.append(f"- {r.rotulo} ({r.tipo}): {r.avaliacoes} de {total} ({_pct(r.percentual)})")
    resto = tabela[tabela["tema"] == "sem_tema"]
    if not resto.empty:
        r = resto.iloc[0]
        linhas.append(f"- {r['rotulo']}: {r['avaliacoes']} de {total} ({_pct(r['percentual'])})")
    return "\n".join(linhas)
