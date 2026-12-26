"""
Voz do Cliente - assistente de avaliações da Olist (Tech Challenge Fase 4, decisão D19)

Uso: streamlit run app.py
"""

import time

import streamlit as st

from src.app import apoio, demo, servico
from src.config import PERIODO_BASE
from src.knowledge_base.temas import TEMAS
from src.rag.pipeline import MENSAGEM_FORA_DO_ESCOPO, filtros_legiveis

st.set_page_config(page_title="Voz do Cliente · Olist", page_icon="💬", layout="wide")


@st.cache_resource(show_spinner="Carregando o índice e os modelos (só na primeira vez, cerca de 30 s)...")
def assistente():
    return servico.criar_assistente()


def usar_exemplo():
    if st.session_state.get("exemplo"):
        st.session_state["pergunta"] = st.session_state["exemplo"]


# ---------- barra lateral ----------

a = assistente()
with st.sidebar:
    st.header("Filtros")
    manual = st.toggle("Ajustar os filtros à mão",
                       help="O assistente extrai os filtros da pergunta; o que você escolher aqui "
                            "substitui só o campo escolhido.")
    ajustes = {}
    if manual:
        nota = st.slider("Nota", 1, 5, (1, 5))
        entregas = st.multiselect("Situação da entrega", list(apoio.ENTREGAS),
                                  format_func=apoio.ENTREGAS.get)
        categorias = st.multiselect("Categoria", a.categorias, format_func=apoio.nome_categoria)
        estados = st.multiselect("Estado", sorted(a.buscador.docs["customer_state"].dropna().unique()))
        lista_meses = apoio.meses(*PERIODO_BASE)
        periodo = st.select_slider("Período", lista_meses, value=(lista_meses[0], lista_meses[-1]))
        if periodo == (lista_meses[0], lista_meses[-1]):
            periodo = None
        ajustes = apoio.montar_ajustes(nota, entregas, categorias, estados, periodo)
    st.divider()
    modo_demo = st.toggle("Modo demonstração", help="Guarda cada resposta e reaproveita quando a mesma "
                          "pergunta volta, sem chamar o Gemini. Útil para gravar o vídeo sem depender do servidor.")
    if modo_demo:
        n = demo.quantas()
        st.caption(f"{n} resposta guardada." if n == 1 else f"{n} respostas guardadas.")
    st.divider()
    st.caption(
        f"Base: {len(a.buscador.docs):,} avaliações com texto da Olist (2016 a 2018). ".replace(",", ".")
        + "Busca híbrida (semântica + BM25) com reranker; respostas do Gemini citando as avaliações. "
        "Detalhes e avaliação em docs/decisoes_tecnicas.md."
    )

# ---------- pergunta ----------

st.title("💬 Voz do Cliente")
st.write("Pergunte o que os clientes da Olist dizem nas avaliações: reclamações, elogios, entrega, produtos...")

st.pills("Exemplos", apoio.EXEMPLOS, key="exemplo", on_change=usar_exemplo, label_visibility="collapsed")
with st.form("pergunta_form"):
    pergunta = st.text_input("Pergunta", key="pergunta", placeholder="Ex.: Quais são as reclamações mais comuns?")
    enviar = st.form_submit_button("Perguntar", type="primary")

if enviar and pergunta.strip():
    with st.spinner("Interpretando, buscando e escrevendo a resposta..."):
        inicio = time.perf_counter()
        try:
            guardado = demo.carregar(pergunta.strip(), ajustes) if modo_demo else None
            resultado = guardado or a.perguntar(pergunta.strip(), ajustes=ajustes or None)
            if modo_demo and guardado is None:
                demo.salvar(pergunta.strip(), ajustes, resultado)
            st.session_state["resultado"] = resultado
            st.session_state["guardado"] = guardado is not None
            st.session_state["ajustado"] = bool(ajustes)
            st.session_state["segundos"] = time.perf_counter() - inicio
            st.session_state.pop("erro", None)
        except Exception as erro:          # rede, cota do Gemini etc.
            st.session_state["erro"] = f"{type(erro).__name__}: {erro}"
            st.session_state.pop("resultado", None)

if "erro" in st.session_state:
    if st.session_state["erro"].startswith(("OSError", "MemoryError", "RuntimeError")):
        st.error("Faltou memória ou houve um erro ao carregar os modelos. Feche outros programas e reinicie o app.")
    else:
        st.error("Não consegui falar com o modelo de linguagem agora. Tente de novo em alguns segundos.")
    st.caption(st.session_state["erro"])

r = st.session_state.get("resultado")
if r is None:
    st.stop()

# ---------- resultado ----------

if not r.no_escopo:
    st.info(MENSAGEM_FORA_DO_ESCOPO, icon="🚫")
    st.caption(f"Motivo: {r.interpretacao.motivo}")
    st.stop()

with st.expander("Como entendi a pergunta", expanded=True):
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Busca:** {r.interpretacao.consulta}")
    origem = "extraídos e ajustados à mão" if st.session_state.get("ajustado") else "extraídos da pergunta"
    c2.markdown(f"**Filtros ({origem}):** {filtros_legiveis(r.filtros)}")
    tipo = "frequência (conta temas em toda a base filtrada)" if r.interpretacao.frequencia else "o que os clientes dizem"
    c3.markdown(f"**Tipo:** {tipo}")
    if st.session_state.get("guardado"):
        st.caption("Resposta guardada no modo demonstração (sem nova chamada ao Gemini).")
    else:
        st.caption(f"Respondido em {st.session_state['segundos']:.1f} s.")

if r.evidencia_fraca:
    st.warning("As avaliações encontradas não respondem bem à pergunta; a resposta pode estar incompleta.")

st.subheader("Resposta")
st.markdown(apoio.destacar_citacoes(r.resposta))

if r.contagem_temas is not None and r.total_contado:
    st.subheader(f"Temas em {r.total_contado:,} avaliações".replace(",", "."))
    st.dataframe(
        apoio.tabela_temas(r.contagem_temas), hide_index=True, width="stretch",
        column_config={"%": st.column_config.ProgressColumn("%", format="%.1f%%", min_value=0, max_value=100)},
    )
    st.caption("Contagem por palavras-chave, só entre quem escreveu avaliação (quem escreve tende a ser "
               "o cliente mais insatisfeito). Uma avaliação pode ter mais de um tema.")

citados, outros = apoio.cartoes(r.evidencias, r.numeros_citados)


def mostrar(cartao):
    with st.container(border=True):
        st.markdown(f"**[{cartao['numero']}]** {cartao['estrelas']} · {cartao['categoria']} · "
                    f"{cartao['estado']} · {cartao['mes']} · entrega: {cartao['entrega']}")
        if cartao["tema"]:
            st.caption(f"Exemplo do tema: {TEMAS[cartao['tema']][0]}")
        st.write(cartao["texto"])
        if cartao["por_que"]:
            st.caption(cartao["por_que"])
        st.caption(f"review_id: {cartao['review_id']}")


if citados:
    st.subheader("Avaliações citadas")
    colunas = st.columns(2)
    for i, cartao in enumerate(citados):
        with colunas[i % 2]:
            mostrar(cartao)
if outros:
    with st.expander(f"Outras {len(outros)} avaliações recuperadas, não citadas"):
        for cartao in outros:
            mostrar(cartao)
