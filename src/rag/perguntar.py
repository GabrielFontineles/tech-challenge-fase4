"""Pergunta ao assistente pela linha de comando.

Uso:
    python src/rag/perguntar.py "Quais as reclamacoes sobre entrega no fim de 2017?"
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.rag.pipeline import Assistente, filtros_legiveis  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pergunta")
    p.add_argument("-k", type=int, default=10, help="avaliacoes usadas como evidencia (padrao: 10)")
    a = p.parse_args()

    print("Carregando indice e modelos...")
    r = Assistente().perguntar(a.pergunta, k=a.k)

    print(f'\nPergunta: "{r.pergunta}"')
    if not r.no_escopo:
        print(f"\n{r.resposta}\n(motivo: {r.interpretacao.motivo})")
        return
    print(f'Consulta: "{r.interpretacao.consulta}" | filtros: {filtros_legiveis(r.filtros)}')
    if r.evidencia_fraca:
        print("Atencao: as avaliacoes encontradas nao respondem bem a pergunta.")
    if r.contagem_temas is not None and r.total_contado:
        print(f"\nTemas em {r.total_contado} avaliacoes com texto (palavras-chave; so quem escreveu):")
        for t in r.contagem_temas.head(8).itertuples(index=False):
            pct = f"{t.percentual:.1f}%".replace(".", ",")
            print(f"  {t.avaliacoes:>6}  {pct:>6}  {t.rotulo}")
    print(f"\n{r.resposta}\n")
    if r.citacoes_invalidas:
        print(f"({r.citacoes_invalidas} citacao(oes) invalida(s) removida(s))")

    print("Avaliacoes citadas:")
    for n in sorted(r.numeros_citados):
        e = r.evidencias.iloc[n - 1]
        categoria = e["categoria"] if isinstance(e["categoria"], str) else "sem categoria"
        print(f"[{n}] nota {e['review_score']} | {categoria} | {e['ano_mes']} | {e['review_id']}")
        print(f"    {e['texto']}")


if __name__ == "__main__":
    main()
