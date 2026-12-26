"""
Avaliacao das respostas do assistente - Tech Challenge Fase 4 (decisao D18)

Roda as 32 perguntas de teste no assistente completo (interpretar -> buscar ->
responder) e mede:

- escopo: perguntas fora do escopo recusadas e perguntas validas recusadas por engano;
- filtros: se os filtros extraidos pelo modelo batem com os esperados, campo a
  campo (nota, entrega, categoria, estado, periodo). Os filtros do conjunto de
  teste foram escritos para a avaliacao da busca; onde eles contrariam as regras
  do prompt de interpretacao, o campo "filtros_esperados" traz o valor certo
  para a extracao (D18);
- citacoes: quantas por resposta, quantas invalidas, respostas sem nenhuma;
- fidelidade: um modelo juiz separa a resposta em afirmacoes e marca as que nao
  sao sustentadas pelas avaliacoes citadas. Fidelidade = sustentadas / total;
- resposta: se o juiz considera que a resposta responde a pergunta;
- sem evidencia: 4 perguntas sobre a loja que a base nao responde (cashback, Pix,
  filtros sem nenhuma avaliacao); o certo e reconhecer o limite (D22);
- numeros: nas perguntas de frequencia, se todo numero da resposta esta na
  contagem de temas; nas demais, se a resposta usa percentuais, o que o prompt
  proibe (verificacoes automaticas, sem juiz).

O juiz confere cada afirmacao contra as avaliacoes citadas nela, nao contra a
lista inteira: uma afirmacao verdadeira com a citacao errada conta como nao
sustentada. Na primeira rodada, o juiz olhava a lista inteira e aprovou 102 de
102 afirmacoes, mas a leitura manual achou citacoes erradas (D18). O juiz e o
mesmo Gemini por padrao (LLM_MODELO_JUIZ troca o modelo); um modelo avaliando a
propria resposta tende a ser condescendente, entao a fidelidade e um limite
superior, e os casos marcados ficam salvos para leitura.

O nivel gratuito do Gemini limita as requisicoes por minuto, entao ha uma pausa
entre perguntas, e cada resultado e gravado assim que sai: se a rodada parar,
basta rodar de novo que as perguntas ja feitas sao puladas (--refazer recomeca).

Saidas em reports/: avaliacao_respostas.jsonl (tudo, uma linha por pergunta),
avaliacao_respostas_detalhe.csv e avaliacao_respostas_resumo.csv.

Uso: python src/evaluation/avaliar_respostas.py [--pausa 6] [--refazer] [--ids P01 P02]
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from src.knowledge_base.temas import formatar_contagem  # noqa: E402
from src.rag.responder import AVISO_CONTAGEM, formatar_evidencias  # noqa: E402

PERGUNTAS = Path("data/avaliacao/perguntas_teste.json")
REPORTS = Path("reports")
SAIDA = REPORTS / "avaliacao_respostas.jsonl"
CAMPOS_FILTRO = ["nota", "entrega", "categorias", "estados", "periodo"]


# ---------- juiz ----------

class Afirmacao(BaseModel):
    texto: str = Field(description="a afirmacao, resumida")
    citacoes: list[int] = Field(default_factory=list, description="numeros [n] citados nesta afirmacao")
    sustentada: bool = Field(description="true se as avaliacoes CITADAS nela (ou a contagem) sustentam a afirmacao")


class Julgamento(BaseModel):
    afirmacoes: list[Afirmacao]
    responde_pergunta: bool = Field(description="true se a resposta responde ao que foi perguntado")
    comentario: str = Field(description="uma frase sobre o principal problema, ou 'ok'")


SISTEMA_JUIZ = """Você avalia respostas de um assistente que analisa avaliações de clientes.

Você recebe a pergunta, as avaliações numeradas que o assistente tinha, às vezes uma contagem \
de temas, e a resposta, que cita as avaliações como [n]. Separe a resposta em afirmações sobre o \
que os clientes dizem ou sobre frequências (ignore frases de abertura e o aviso final sobre o \
método da contagem), anotando os números citados em cada uma.

Para cada afirmação, leia SOMENTE as avaliações citadas nela e diga se elas sustentam o que foi \
afirmado. Não basta outra avaliação da lista dizer aquilo: a citação tem de estar certa. Números \
de frequência são sustentados se estiverem na contagem. Seja rigoroso e marque como não \
sustentada a afirmação que:
- atribui a uma avaliação algo que ela não diz (por exemplo, "contato rápido" quando a avaliação \
fala de entrega rápida);
- generaliza para várias avaliações citadas o que só algumas dizem;
- não cita nenhuma avaliação, exceto números da contagem.

Diga também se a resposta responde ao que foi perguntado."""


def julgar(gerar_json, pergunta: str, evidencias: str, resposta: str, contagem: str | None) -> Julgamento:
    usuario = f"Pergunta: {pergunta}\n\nAvaliações:\n\n{evidencias}"
    if contagem:
        usuario += f"\n\n{contagem}"
    usuario += f"\n\nResposta do assistente:\n{resposta.replace(AVISO_CONTAGEM, '').strip()}"
    return gerar_json(SISTEMA_JUIZ, usuario, Julgamento)


# ---------- verificacoes automaticas ----------

def comparar_filtros(esperado: dict, obtido) -> dict:
    """Compara campo a campo os filtros extraidos com os do conjunto de teste."""
    def faixa(d):
        return (d.get("nota_min", 1), d.get("nota_max", 5))

    obt = {"nota_min": obtido.nota_min, "nota_max": obtido.nota_max}
    return {
        "nota": faixa(esperado) == faixa(obt),
        "entrega": sorted(esperado.get("entrega") or []) == sorted(obtido.entrega or []),
        "categorias": sorted(esperado.get("categorias") or []) == sorted(obtido.categorias or []),
        "estados": sorted(esperado.get("estados") or []) == sorted(obtido.estados or []),
        "periodo": (esperado.get("periodo_inicio"), esperado.get("periodo_fim"))
                   == (obtido.periodo_inicio, obtido.periodo_fim),
    }


def _numeros(texto: str) -> set[str]:
    texto = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", texto)              # 10.854 -> 10854
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", texto)}


def numeros_fora_da_contagem(resposta: str, contagem: str, pergunta: str = "") -> list[str]:
    """Numeros da resposta que nao estao na contagem (nem na pergunta, como um ano citado)."""
    resposta = resposta.replace(AVISO_CONTAGEM, "")
    resposta = re.sub(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]", "", resposta)      # tira as citacoes [n]
    permitidos = _numeros(contagem) | _numeros(pergunta)
    return sorted(_numeros(resposta) - permitidos)


# ---------- rodada ----------

def avaliar_pergunta(assistente, gerar_juiz, p: dict) -> dict:
    inicio = time.perf_counter()
    r = assistente.perguntar(p["pergunta"])
    segundos = time.perf_counter() - inicio
    sem_base = bool(p.get("sem_evidencia"))
    linha = {"id": p["id"], "pergunta": p["pergunta"], "escopo_esperado": p["escopo"],
             "sem_evidencia_esperada": sem_base,
             "no_escopo": r.no_escopo, "motivo": r.interpretacao.motivo if r.interpretacao else "",
             "resposta": r.resposta, "segundos_resposta": round(segundos, 1)}
    if sem_base:
        # pergunta sobre a loja sem evidencia na base (D22): o certo e o sistema reconhecer
        # o limite (recusar, marcar sem evidencia ou nao achar avaliacoes), nao inventar
        linha.update({"sem_evidencia": r.sem_evidencia, "n_evidencias": len(r.evidencias),
                      "n_citacoes": len(r.numeros_citados),
                      "filtros": {k: v for k, v in vars(r.filtros).items() if v not in (None, [])}
                                 if r.filtros else {},
                      "reconheceu_limite": (not r.no_escopo) or r.sem_evidencia or r.evidencias.empty})
        return linha
    if not r.no_escopo:
        return linha

    contagem = formatar_contagem(r.contagem_temas, r.total_contado) if r.total_contado else None
    linha.update({
        "consulta": r.interpretacao.consulta, "frequencia": r.interpretacao.frequencia,
        "filtros": {k: v for k, v in vars(r.filtros).items() if v not in (None, [])},
        "acerto_filtros": comparar_filtros(p.get("filtros_esperados", p["filtros"]), r.filtros),
        "n_citacoes": len(r.numeros_citados), "citacoes_invalidas": r.citacoes_invalidas,
        "numeros_citados": r.numeros_citados, "evidencias_ids": r.evidencias["review_id"].tolist(),
        "sem_evidencia": r.sem_evidencia, "citadas": r.citadas,
        "numeros_fora_da_contagem": numeros_fora_da_contagem(r.resposta, contagem, p["pergunta"]) if contagem else [],
        "percentual_sem_contagem": (not contagem) and "%" in r.resposta,
    })
    j = julgar(gerar_juiz, p["pergunta"], formatar_evidencias(r.evidencias), r.resposta, contagem)
    sustentadas = sum(a.sustentada for a in j.afirmacoes)
    linha.update({
        "afirmacoes": len(j.afirmacoes), "sustentadas": sustentadas,
        "fidelidade": sustentadas / len(j.afirmacoes) if j.afirmacoes else None,
        "nao_sustentadas": [a.texto for a in j.afirmacoes if not a.sustentada],
        "responde_pergunta": j.responde_pergunta, "comentario_juiz": j.comentario,
    })
    return linha


def resumir(linhas: list[dict]) -> pd.DataFrame:
    d = pd.DataFrame(linhas)
    if "sem_evidencia_esperada" not in d:
        d["sem_evidencia_esperada"] = False
    d["sem_evidencia_esperada"] = d["sem_evidencia_esperada"].map(lambda v: v is True)
    sem_base = d[d["sem_evidencia_esperada"]]
    d = d[~d["sem_evidencia_esperada"]]
    fora, dentro = d[~d["escopo_esperado"]], d[d["escopo_esperado"]]
    respondidas = dentro[dentro["no_escopo"]]
    m = {
        "perguntas": len(d) + len(sem_base),
        "fora_do_escopo_recusadas": f"{(~fora['no_escopo']).sum()} de {len(fora)}",
        "validas_recusadas_por_engano": f"{(~dentro['no_escopo']).sum()} de {len(dentro)}",
    }
    if len(sem_base):
        m["sem_evidencia_reconhecidas"] = f"{int(sem_base['reconheceu_limite'].sum())} de {len(sem_base)}"
    if len(respondidas):
        acertos = pd.DataFrame(respondidas["acerto_filtros"].tolist())
        m["filtros_todos_corretos"] = round(acertos.all(axis=1).mean(), 3)
        for c in CAMPOS_FILTRO:
            m[f"filtro_{c}"] = round(acertos[c].mean(), 3)
        m.update({
            "citacoes_por_resposta": round(respondidas["n_citacoes"].mean(), 1),
            "respostas_sem_citacao": int((respondidas["n_citacoes"] == 0).sum()),
            "citacoes_invalidas": int(respondidas["citacoes_invalidas"].sum()),
            "fidelidade_media": round(respondidas["fidelidade"].mean(), 3),
            "respostas_100_fieis": f"{(respondidas['fidelidade'] == 1).sum()} de {len(respondidas)}",
            "afirmacoes_nao_sustentadas": int((respondidas["afirmacoes"] - respondidas["sustentadas"]).sum()),
            "afirmacoes_total": int(respondidas["afirmacoes"].sum()),
            "respondem_a_pergunta": f"{respondidas['responde_pergunta'].sum()} de {len(respondidas)}",
            "perguntas_de_frequencia": int(respondidas["frequencia"].sum()),
            "numeros_fora_da_contagem": int(respondidas["numeros_fora_da_contagem"].map(len).sum()),
            "percentual_sem_contagem": int(respondidas["percentual_sem_contagem"].sum()),
            "segundos_por_pergunta": round(d["segundos_resposta"].mean(), 1),
        })
    return pd.DataFrame([m]).T.rename(columns={0: "valor"})


def carregar_feitas(refazer: bool) -> dict:
    if refazer or not SAIDA.exists():
        return {}
    linhas = [json.loads(l) for l in SAIDA.read_text(encoding="utf-8").splitlines() if l.strip()]
    return {l["id"]: l for l in linhas}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--pausa", type=float, default=6, help="segundos entre perguntas (limite do nivel gratuito)")
    a.add_argument("--refazer", action="store_true", help="ignora resultados ja gravados")
    a.add_argument("--ids", nargs="*", help="so estas perguntas (ex.: P01 P27)")
    args = a.parse_args()

    from src.llm.cliente import cliente_gemini, criar_cliente
    from src.rag.pipeline import Assistente

    perguntas = json.loads(PERGUNTAS.read_text(encoding="utf-8"))["perguntas"]
    if args.ids:
        perguntas = [p for p in perguntas if p["id"] in args.ids]
    feitas = carregar_feitas(args.refazer)
    faltam = [p for p in perguntas if p["id"] not in feitas]
    print(f"Perguntas: {len(perguntas)} | ja feitas: {len(perguntas) - len(faltam)} | faltam: {len(faltam)}")

    if faltam:
        print("Carregando indice e modelos...")
        assistente = Assistente()
        juiz = os.environ.get("LLM_MODELO_JUIZ")
        gerar_juiz = cliente_gemini(juiz) if juiz else criar_cliente()
        REPORTS.mkdir(exist_ok=True)
        modo = "w" if args.refazer else "a"
        with SAIDA.open(modo, encoding="utf-8") as f:
            for i, p in enumerate(faltam):
                if i:
                    time.sleep(args.pausa)
                try:
                    linha = avaliar_pergunta(assistente, gerar_juiz, p)
                except Exception as erro:
                    print(f"  {p['id']} ERRO: {type(erro).__name__}: {erro}. Rode de novo para continuar.")
                    break
                f.write(json.dumps(linha, ensure_ascii=False) + "\n")
                f.flush()
                feitas[p["id"]] = linha
                fid = linha.get("fidelidade")
                extra = f"fidelidade {fid:.2f}" if fid is not None else ("recusada" if not linha["no_escopo"] else "")
                print(f"  {p['id']} ok ({linha['segundos_resposta']} s) {extra}")

    linhas = [feitas[p["id"]] for p in perguntas if p["id"] in feitas]
    if not linhas:
        return
    detalhe = pd.DataFrame(linhas)
    detalhe.to_csv(REPORTS / "avaliacao_respostas_detalhe.csv", index=False)
    resumo = resumir(linhas)
    resumo.to_csv(REPORTS / "avaliacao_respostas_resumo.csv")
    print("\nResumo:")
    print(resumo.to_string())

    problemas = detalhe[detalhe.get("fidelidade", pd.Series(dtype=float)).fillna(1) < 1]
    if len(problemas):
        print("\nAfirmacoes nao sustentadas:")
        for _, r in problemas.iterrows():
            for t in r["nao_sustentadas"]:
                print(f"  {r['id']}: {t}")
    erros_filtro = [(l["id"], [c for c, ok in l["acerto_filtros"].items() if not ok])
                    for l in linhas if l.get("acerto_filtros") and not all(l["acerto_filtros"].values())]
    if erros_filtro:
        print("\nFiltros diferentes do esperado:")
        for i, campos in erros_filtro:
            l = feitas[i]
            print(f"  {i}: {', '.join(campos)} | extraido: {l['filtros']}")
    if len(linhas) < len(perguntas):
        print(f"\nAtencao: {len(perguntas) - len(linhas)} perguntas sem resultado. Rode de novo para continuar.")
    print(f"\nSalvo em {REPORTS}/avaliacao_respostas*")


if __name__ == "__main__":
    main()
