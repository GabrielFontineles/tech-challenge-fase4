"""
Gera docs/exemplos_respostas.md: perguntas e respostas reais do assistente.

As perguntas sao as do enunciado do Tech Challenge (exemplos de exploracao e do
desafio de metadados) mais dois casos de limite: uma pergunta sobre a loja sem
evidencia na base e uma fora do escopo. Cada exemplo mostra como a pergunta foi
entendida (consulta, filtros, tipo), a resposta e as avaliacoes citadas, com o
motivo de cada uma ter sido recuperada. Nada e editado a mao: rodar de novo
regenera o arquivo.

Uso: python src/rag/gerar_exemplos.py [--pausa 6]
"""

import argparse
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.app.apoio import cartoes  # noqa: E402
from src.rag.pipeline import filtros_legiveis  # noqa: E402

SAIDA = Path("docs/exemplos_respostas.md")

EXEMPLOS = [
    ("Investigação de reclamações", "Quais são os principais problemas relatados pelos clientes em suas avaliações?"),
    ("Investigação de um tema específico", "O que os clientes relatam sobre problemas relacionados à entrega?"),
    ("Busca por experiências positivas", "Quais aspectos da experiência de compra são mais elogiados pelos clientes?"),
    ("Investigação de insatisfação", "Quais padrões podem ser identificados nas avaliações de clientes insatisfeitos?"),
    ("Exploração baseada em evidências",
     "Quais avaliações sustentam a conclusão de que existem problemas recorrentes relacionados ao prazo de entrega?"),
    ("Metadados: nota", "Quais são os principais problemas relatados nas avaliações com nota baixa?"),
    ("Metadados: categoria", "O que os clientes mais elogiam em produtos de beleza e saúde?"),
    ("Limite: sem evidência na base", "Os clientes elogiam o programa de cashback da loja?"),
    ("Limite: fora do escopo", "Qual é a capital da França?"),
]


def bloco(tipo: str, r) -> str:
    linhas = [f"## {tipo}", "", f"**Pergunta:** {r.pergunta}", ""]
    if not r.no_escopo:
        linhas += [f"**Resposta:** {r.resposta}", "", f"*Motivo da recusa (Gemini):* {r.interpretacao.motivo}", ""]
        return "\n".join(linhas)
    i = r.interpretacao
    linhas += [f"**Como foi entendida:** busca \"{i.consulta}\" · filtros: {filtros_legiveis(r.filtros)} · "
               f"tipo: {'frequência (contagem de temas)' if i.frequencia else 'o que os clientes dizem'}", ""]
    if r.evidencia_fraca:
        linhas += ["> Aviso do sistema: as avaliações encontradas não respondem bem à pergunta.", ""]
    linhas += ["**Resposta:**", "", r.resposta, ""]
    if r.contagem_temas is not None and r.total_contado:
        linhas += [f"**Temas em {r.total_contado:,} avaliações** (palavras-chave):".replace(",", "."), "",
                   "| Tema | Avaliações | % |", "| --- | --- | --- |"]
        for t in r.contagem_temas[r.contagem_temas["tema"] != "sem_tema"].head(6).itertuples(index=False):
            linhas.append(f"| {t.rotulo} | {t.avaliacoes} | {t.percentual:.1f}% |".replace(".", ","))
        linhas.append("")
    citados, _ = cartoes(r.evidencias, r.numeros_citados)
    if citados:
        linhas += ["**Avaliações citadas:**", ""]
        for c in citados:
            origem = f"exemplo do tema {c['tema']}" if c["tema"] else (c["por_que"] or "")
            linhas.append(f"- **[{c['numero']}]** nota {c['nota']} · {c['categoria']} · {c['estado']} · {c['mes']} · "
                          f"entrega: {c['entrega']} — \"{c['texto']}\" <br>`{c['review_id']}` · {origem}")
        linhas.append("")
    return "\n".join(linhas)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--pausa", type=float, default=6, help="segundos entre perguntas (nivel gratuito do Gemini)")
    args = a.parse_args()

    from src.rag.pipeline import Assistente
    print("Carregando indice e modelos...")
    assistente = Assistente()
    blocos = []
    for n, (tipo, pergunta) in enumerate(EXEMPLOS):
        if n:
            time.sleep(args.pausa)
        r = assistente.perguntar(pergunta)
        blocos.append(bloco(tipo, r))
        print(f"  ok: {pergunta}")

    cabecalho = ["# Exemplos de perguntas e respostas", "",
                 f"Respostas reais do assistente, geradas em {date.today():%d/%m/%Y} por `python src/rag/gerar_exemplos.py`, "
                 "sem edição manual. As perguntas são as do enunciado do Tech Challenge (exemplos de exploração e "
                 "desafio de metadados), mais dois casos de limite. Cada citação [n] aponta para a avaliação "
                 "de mesmo número na lista abaixo da resposta.", ""]
    SAIDA.write_text("\n".join(cabecalho + blocos), encoding="utf-8")
    print(f"\nSalvo em {SAIDA}")


if __name__ == "__main__":
    main()
