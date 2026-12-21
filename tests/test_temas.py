import json
from pathlib import Path

import pandas as pd

from src.knowledge_base.temas import TEMAS, contar_temas, formatar_contagem, marcar_temas, tipos_excluidos
from src.retrieval.retriever import sem_acento


def test_padroes_iguais_aos_do_criterio_de_avaliacao():
    """Os temas da contagem e o criterio da avaliacao da busca (D12) usam os mesmos padroes."""
    criterio = json.loads(Path("data/avaliacao/perguntas_teste.json").read_text(encoding="utf-8"))["temas"]
    assert {nome: padrao for nome, (_, _, padrao) in TEMAS.items()} == criterio


def textos(*lista):
    return pd.Series(lista).map(sem_acento)


def test_marcar_temas_sem_acento_e_varios_temas():
    m = marcar_temas(textos("Não recebi e pedi reembolso", "Chegou antes do prazo, recomendo", "ok"))
    assert m.loc[0, "nao_recebido"] and m.loc[0, "reembolso"]
    assert m.loc[1, "rapidez"] and m.loc[1, "recomendacao"]
    assert not m.loc[2].any()


def test_contar_temas_com_mascara_e_linha_sem_tema():
    m = marcar_temas(textos("Não recebi", "Não recebi, atrasou", "ok", "Recomendo"))
    tabela, total = contar_temas(m, mascara=[True, True, True, False])
    assert total == 3
    t = tabela.set_index("tema")
    assert t.loc["nao_recebido", "avaliacoes"] == 2 and t.loc["nao_recebido", "percentual"] == 66.7
    assert t.loc["sem_tema", "avaliacoes"] == 1
    assert "recomendacao" not in t.index           # temas sem mencao ficam de fora
    assert tabela["tema"].iloc[-1] == "sem_tema"   # sempre no fim


def test_contar_temas_vazio():
    tabela, total = contar_temas(marcar_temas(textos("Não recebi")), mascara=[False])
    assert total == 0 and tabela.empty


def test_formatar_contagem_com_virgula():
    m = marcar_temas(textos("Não recebi", "Não recebi", "ok"))
    texto = formatar_contagem(*contar_temas(m))
    assert "Contagem de temas em 3 avaliações" in texto
    assert "Pedido não recebido (reclamacao): 2 de 3 (66,7%)" in texto
    assert texto.splitlines()[-1].startswith("- Nenhum tema identificado: 1 de 3")


def test_elogios_ficam_fora_da_contagem_de_reclamacoes():
    m = marcar_temas(textos("Não recebi, não recomendo"))
    assert tipos_excluidos(1, 2) == {"elogio"} and tipos_excluidos(4, 5) == {"reclamacao"}
    assert tipos_excluidos(1, 5) == set()
    tabela, _ = contar_temas(m, excluir=tipos_excluidos(1, 2))
    assert "recomendacao" not in set(tabela["tema"]) and "nao_recebido" in set(tabela["tema"])
