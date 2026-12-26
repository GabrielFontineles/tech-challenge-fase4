"""Testes do fluxo de RAG com um modelo de linguagem falso (sem chamar a API)."""

import pandas as pd

from src.rag.interpretar import Interpretacao, interpretar, para_filtros
from src.rag.pipeline import MENSAGEM_FORA_DO_ESCOPO, Assistente, filtros_legiveis
from src.rag.responder import RespostaModelo, extrair_citacoes, formatar_evidencias, gerar_resposta
from src.retrieval.retriever import Filtros

CATEGORIAS = ["cama_mesa_banho", "informatica_acessorios"]


def modelo_falso(interpretacao=None, resposta="Atrasos frequentes [1, 2] e defeitos [9].", chamadas=None):
    """Devolve respostas fixas conforme o esquema pedido e registra as chamadas."""
    def gerar_json(sistema, usuario, esquema):
        if chamadas is not None:
            chamadas.append((esquema.__name__, usuario))
        if esquema is Interpretacao:
            return interpretacao or Interpretacao(no_escopo=True, motivo="ok", consulta="atraso na entrega",
                                                  nota_max=2)
        return RespostaModelo(resposta=resposta, sem_evidencia=False)
    return gerar_json


def evidencias(n=3, nota_reranker=0.9):
    return pd.DataFrame({
        "review_id": [f"id{i}" for i in range(1, n + 1)],
        "texto": [f"texto {i}" for i in range(1, n + 1)],
        "review_score": [1] * n, "categoria": ["cama_mesa_banho"] * n, "customer_state": ["SP"] * n,
        "ano_mes": ["2017-11"] * n, "entrega": ["atrasada"] * n,
        "score_reranker": [nota_reranker] * n,
    })


class BuscadorFalso:
    def __init__(self, resultado):
        self.docs = pd.DataFrame({
            "review_id": ["d1", "d2", "d3"],
            "texto": ["Não recebi o produto até hoje, péssimo", "Atrasou demais e não recebi nada ainda",
                      "Ótima qualidade, recomendo a todos vocês"],
            "review_score": [1, 2, 5], "categoria": CATEGORIAS + ["cama_mesa_banho"],
            "customer_state": ["SP", "RJ", "SP"], "ano_mes": ["2017-11"] * 3, "entrega": ["atrasada"] * 3,
        })
        self.resultado = resultado
        self.chamadas = []

    def buscar(self, pergunta, k=10, filtros=None):
        self.chamadas.append((pergunta, filtros))
        return self.resultado.head(k)


def test_filtros_invalidos_sao_descartados():
    i = Interpretacao(no_escopo=True, motivo="", consulta="x", nota_min=0, nota_max=9,
                      categorias=["cama_mesa_banho", "nao_existe"], estados=["sp", "XX"],
                      periodo_inicio="2015-01", periodo_fim="2017-13")
    f = para_filtros(i, CATEGORIAS)
    assert (f.nota_min, f.nota_max) == (1, 5)
    assert f.categorias == ["cama_mesa_banho"]
    assert f.estados == ["SP"]
    assert f.periodo_inicio == "2016-09"     # limitado ao periodo da base
    assert f.periodo_fim is None             # mes 13 e invalido


def test_periodo_invertido_e_notas_invertidas_sao_ignorados():
    i = Interpretacao(no_escopo=True, motivo="", consulta="x", nota_min=4, nota_max=2,
                      periodo_inicio="2018-05", periodo_fim="2017-01")
    f = para_filtros(i, CATEGORIAS)
    assert (f.nota_min, f.nota_max) == (1, 5)
    assert f.periodo_inicio is None and f.periodo_fim is None


def test_interpretar_usa_a_pergunta_se_a_consulta_vier_vazia():
    falso = modelo_falso(Interpretacao(no_escopo=True, motivo="", consulta="  "))
    i, _ = interpretar("Como foi a entrega?", falso, CATEGORIAS)
    assert i.consulta == "Como foi a entrega?"


def test_citacoes_invalidas_sao_removidas():
    texto, citadas, invalidas = extrair_citacoes("Atraso [1, 2] e defeito [9]. Frete [2; 3].", 3)
    assert texto == "Atraso [1, 2] e defeito. Frete [2, 3]."
    assert citadas == [1, 2, 3]
    assert invalidas == 1


def test_evidencias_numeradas_com_metadados():
    texto = formatar_evidencias(evidencias(2))
    assert texto.startswith("[1] nota 1 | cama_mesa_banho | SP | 2017-11 | entrega: atrasada\ntexto 1")
    assert "[2]" in texto
    sem = evidencias(1).assign(categoria=[None])
    assert "sem categoria" in formatar_evidencias(sem)


def test_resposta_troca_numeros_por_ids():
    r = gerar_resposta("p", evidencias(3), modelo_falso())
    assert r["citadas"] == ["id1", "id2"]
    assert r["citacoes_invalidas"] == 1
    assert r["maior_nota_reranker"] == 0.9


def test_aviso_vem_do_modelo_e_nao_da_nota_do_reranker():
    # nota baixa com boas evidencias (pergunta ampla): sem aviso
    assert not gerar_resposta("p", evidencias(3, nota_reranker=0.01), modelo_falso())["evidencia_fraca"]

    def sem_evidencia(sistema, usuario, esquema):
        return RespostaModelo(resposta="As avaliacoes nao tratam disso.", sem_evidencia=True)
    assert gerar_resposta("p", evidencias(3), sem_evidencia)["evidencia_fraca"]


def test_sem_resultados_nao_chama_o_modelo():
    chamadas = []
    r = gerar_resposta("p", evidencias(0), modelo_falso(chamadas=chamadas))
    assert r["sem_evidencia"] and chamadas == []


def test_fora_do_escopo_nao_busca():
    buscador = BuscadorFalso(evidencias())
    falso = modelo_falso(Interpretacao(no_escopo=False, motivo="conhecimento geral", consulta="x"))
    r = Assistente(buscador, falso).perguntar("Qual a capital da Franca?")
    assert not r.no_escopo and r.resposta == MENSAGEM_FORA_DO_ESCOPO
    assert buscador.chamadas == []


def test_fluxo_completo_usa_consulta_e_filtros_extraidos():
    buscador = BuscadorFalso(evidencias())
    chamadas = []
    r = Assistente(buscador, modelo_falso(chamadas=chamadas)).perguntar("Reclamacoes de atraso?")
    consulta, filtros = buscador.chamadas[0]
    assert consulta == "atraso na entrega" and filtros.nota_max == 2
    assert [c[0] for c in chamadas] == ["Interpretacao", "RespostaModelo"]
    assert "Reclamacoes de atraso?" in chamadas[1][1]     # a resposta usa a pergunta original
    assert r.citadas == ["id1", "id2"]


def test_filtros_informados_substituem_os_extraidos():
    buscador = BuscadorFalso(evidencias())
    Assistente(buscador, modelo_falso()).perguntar("p", filtros=Filtros(nota_min=4))
    assert buscador.chamadas[0][1].nota_min == 4


def test_filtros_legiveis():
    assert filtros_legiveis(Filtros()) == "nenhum"
    f = Filtros(nota_max=2, categorias=["cama_mesa_banho"], periodo_inicio="2017-10", periodo_fim="2017-12")
    assert filtros_legiveis(f) == "nota 1-2; categoria: cama_mesa_banho; periodo: 2017-10 a 2017-12"


def test_pergunta_de_frequencia_conta_temas_com_os_filtros():
    buscador = BuscadorFalso(evidencias())
    chamadas = []
    interp = Interpretacao(no_escopo=True, motivo="", consulta="reclamacoes", frequencia=True, nota_max=2)
    r = Assistente(buscador, modelo_falso(interp, chamadas=chamadas)).perguntar("Quais as reclamacoes mais comuns?")
    assert r.total_contado == 2                         # so as notas 1 e 2
    linha = r.contagem_temas.set_index("tema").loc["nao_recebido"]
    assert linha["avaliacoes"] == 2 and linha["percentual"] == 100.0
    assert "Contagem de temas em 2 avaliações" in chamadas[1][1]
    # exemplos tirados dos temas contados, nao da busca
    assert buscador.chamadas == []
    assert set(r.evidencias["tema_exemplo"]) == {"nao_recebido"} and len(r.evidencias) == 2
    assert r.resposta.endswith("tende a ser o cliente mais insatisfeito.")   # aviso fixo, no codigo


def test_pergunta_comum_nao_conta_temas():
    buscador = BuscadorFalso(evidencias())
    chamadas = []
    r = Assistente(buscador, modelo_falso(chamadas=chamadas)).perguntar("O que dizem do atraso?")
    assert r.contagem_temas is None
    assert "Contagem de temas" not in chamadas[1][1]


def test_ajustes_trocam_so_os_campos_escolhidos():
    buscador = BuscadorFalso(evidencias())
    Assistente(buscador, modelo_falso()).perguntar("Reclamações?", ajustes={"categorias": ["cama_mesa_banho"]})
    f = buscador.chamadas[0][1]
    assert f.nota_max == 2 and f.categorias == ["cama_mesa_banho"]     # a nota extraida continua


def test_exemplo_em_markdown():
    from src.rag.gerar_exemplos import bloco
    r = Assistente(BuscadorFalso(evidencias()), modelo_falso()).perguntar("Reclamações de atraso?")
    texto = bloco("Investigação", r)
    assert texto.startswith("## Investigação") and "**Pergunta:** Reclamações de atraso?" in texto
    assert "filtros: nota 1-2" in texto and "**[1]** nota 1" in texto and "`id1`" in texto
    fora = Assistente(BuscadorFalso(evidencias()),
                      modelo_falso(Interpretacao(no_escopo=False, motivo="geral", consulta="x"))).perguntar("Capital?")
    assert "Motivo da recusa" in bloco("Limite", fora)
