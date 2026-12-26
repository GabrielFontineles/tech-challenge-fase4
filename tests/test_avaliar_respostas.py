from src.evaluation.avaliar_respostas import (Afirmacao, Julgamento, avaliar_pergunta, comparar_filtros,
                                              numeros_fora_da_contagem, resumir)
from src.rag.interpretar import Interpretacao
from src.rag.pipeline import Assistente
from src.retrieval.retriever import Filtros
from tests.test_rag import BuscadorFalso, evidencias, modelo_falso


def test_comparar_filtros_campo_a_campo():
    obtido = Filtros(nota_max=2, entrega=["atrasada"], periodo_inicio="2017-10", periodo_fim="2017-12")
    r = comparar_filtros({"nota_max": 2, "periodo_inicio": "2017-10", "periodo_fim": "2017-12"}, obtido)
    assert r == {"nota": True, "entrega": False, "categorias": True, "estados": True, "periodo": True}
    assert all(comparar_filtros({}, Filtros()).values())


def test_numeros_fora_da_contagem():
    contagem = "- Pedido não recebido (reclamacao): 3070 de 10854 (28,3%)"
    ok = "Não recebido: 3.070 de 10.854 (28,3%) [1, 2]. A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito."
    assert numeros_fora_da_contagem(ok, contagem) == []
    assert numeros_fora_da_contagem("Cerca de 35% citam atraso [3].", contagem) == ["35"]
    assert numeros_fora_da_contagem("No fim de 2017, 28,3%.", contagem, "fim de 2017?") == []


def juiz_falso(sustentadas=(True, False)):
    def gerar_json(sistema, usuario, esquema):
        assert esquema is Julgamento and "Resposta do assistente" in usuario
        return Julgamento(afirmacoes=[Afirmacao(texto=f"a{i}", sustentada=s) for i, s in enumerate(sustentadas)],
                          responde_pergunta=True, comentario="ok")
    return gerar_json


def test_avaliar_pergunta_no_escopo_e_fora():
    assistente = Assistente(BuscadorFalso(evidencias()), modelo_falso())
    p = {"id": "P01", "pergunta": "Reclamações de atraso?", "escopo": True, "filtros": {"nota_max": 2}}
    l = avaliar_pergunta(assistente, juiz_falso(), p)
    assert l["fidelidade"] == 0.5 and l["nao_sustentadas"] == ["a1"]
    assert l["acerto_filtros"]["nota"] and l["n_citacoes"] == 2 and l["citacoes_invalidas"] == 1
    assert not l["percentual_sem_contagem"]

    fora = Assistente(BuscadorFalso(evidencias()),
                      modelo_falso(Interpretacao(no_escopo=False, motivo="geral", consulta="x")))
    l2 = avaliar_pergunta(fora, juiz_falso(), {"id": "P27", "pergunta": "Capital?", "escopo": False, "filtros": {}})
    assert not l2["no_escopo"] and "fidelidade" not in l2


def test_resumo():
    assistente = Assistente(BuscadorFalso(evidencias()), modelo_falso())
    dentro = avaliar_pergunta(assistente, juiz_falso((True, True)),
                              {"id": "P01", "pergunta": "x", "escopo": True, "filtros": {"nota_max": 2}})
    fora = {"id": "P27", "pergunta": "y", "escopo_esperado": False, "no_escopo": False, "segundos_resposta": 1.0}
    r = resumir([dentro, fora])["valor"]
    assert r["fora_do_escopo_recusadas"] == "1 de 1"
    assert r["validas_recusadas_por_engano"] == "0 de 1"
    assert r["fidelidade_media"] == 1.0 and r["filtros_todos_corretos"] == 1.0


def test_pergunta_sem_evidencia_conta_se_o_limite_foi_reconhecido():
    p = {"id": "P35", "pergunta": "Reclamações de RR em 2016?", "escopo": True, "sem_evidencia": True,
         "filtros": {"nota_max": 2}}
    vazio = Assistente(BuscadorFalso(evidencias(0)), modelo_falso())
    l = avaliar_pergunta(vazio, juiz_falso(), p)        # nenhuma avaliacao com os filtros
    assert l["reconheceu_limite"] and "fidelidade" not in l
    inventou = Assistente(BuscadorFalso(evidencias()), modelo_falso())
    l2 = avaliar_pergunta(inventou, juiz_falso(), p)     # respondeu como se houvesse evidencia
    assert not l2["reconheceu_limite"]
    r = resumir([l, l2])["valor"]
    assert r["sem_evidencia_reconhecidas"] == "1 de 2" and r["validas_recusadas_por_engano"] == "0 de 0"
