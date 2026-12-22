"""Testes do app Streamlit com um assistente falso (sem modelos nem API)."""

import pytest

from src.app import apoio, servico
from src.rag.interpretar import Interpretacao
from src.rag.pipeline import Assistente
from tests.test_rag import BuscadorFalso, evidencias, modelo_falso

st = pytest.importorskip("streamlit")
AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


def test_montar_ajustes_so_com_campos_mexidos_e_meses():
    assert apoio.montar_ajustes((1, 5), [], [], [], None) == {}
    a = apoio.montar_ajustes((1, 5), [], ["cama_mesa_banho"], [], ("2017-10", "2017-12"))
    assert a == {"categorias": ["cama_mesa_banho"], "periodo_inicio": "2017-10", "periodo_fim": "2017-12"}
    assert apoio.montar_ajustes((4, 5), [], [], ["SP"]) == {"nota_min": 4, "nota_max": 5, "estados": ["SP"]}
    assert apoio.meses("2017-11", "2018-01") == ["2017-11", "2017-12", "2018-01"]


def test_destacar_citacoes_e_cartoes():
    assert apoio.destacar_citacoes("Atraso [1, 2] e defeito [3].") == "Atraso **[1, 2]** e defeito **[3]**."
    citados, outros = apoio.cartoes(evidencias(3), [3, 1])
    assert [c["numero"] for c in citados] == [1, 3] and [c["numero"] for c in outros] == [2]
    assert citados[0]["estrelas"] == "nota 1 ★" and citados[0]["categoria"] == "cama mesa banho"
    assert citados[0]["entrega"] == "Atrasada"


def rodar_app(monkeypatch, interpretacao=None):
    assistente = Assistente(BuscadorFalso(evidencias()), modelo_falso(interpretacao))
    monkeypatch.setattr(servico, "criar_assistente", lambda: assistente)
    st.cache_resource.clear()                 # o app guarda o assistente entre execucoes
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.run()
    at.text_input(key="pergunta").input("Reclamações de atraso?")
    at.button[0].click().run()
    assert not at.exception
    return at


def test_app_responde_com_citacoes(monkeypatch):
    at = rodar_app(monkeypatch)
    textos = " ".join(m.value for m in at.markdown)
    assert "**[1, 2]**" in textos                          # resposta com citacoes destacadas
    assert "Avaliações citadas" in [s.value for s in at.subheader]


def test_app_fora_do_escopo(monkeypatch):
    at = rodar_app(monkeypatch, Interpretacao(no_escopo=False, motivo="conhecimento geral", consulta="x"))
    assert at.info and "Só consigo responder" in at.info[0].value


def test_app_frequencia_mostra_tabela_de_temas(monkeypatch):
    at = rodar_app(monkeypatch, Interpretacao(no_escopo=True, motivo="", consulta="reclamacoes",
                                              frequencia=True, nota_max=2))
    assert any(s.value.startswith("Temas em 2 avaliações") for s in at.subheader)
    assert at.dataframe and "Pedido não recebido" in at.dataframe[0].value["Tema"].tolist()
