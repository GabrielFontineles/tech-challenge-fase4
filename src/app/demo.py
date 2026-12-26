"""Modo demonstracao do app (decisao D20).

O nivel gratuito do Gemini devolve erro 503 com frequencia. Para a gravacao do
video nao depender disso, o modo demonstracao guarda em disco cada resposta dada
(chave: pergunta + filtros ajustados a mao) e, quando a mesma pergunta volta,
mostra a resposta guardada em vez de chamar o modelo. Perguntas novas continuam
ao vivo. Os arquivos ficam em data/demo/, fora do Git.
"""

import hashlib
import json
import pickle
from dataclasses import asdict, fields
from pathlib import Path
from typing import Optional

PASTA = Path("data/demo")


def chave(pergunta: str, ajustes: Optional[dict]) -> str:
    texto = json.dumps({"p": " ".join(pergunta.lower().split()), "a": ajustes or {}},
                       sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:16]


def para_dict(resultado) -> dict:
    """O Resultado vira um dicionario de tipos simples (e DataFrames) antes de ir para o
    disco. Guardar o objeto direto falha no Streamlit, que recarrega os modulos quando o
    codigo muda: a classe do objeto guardado deixa de ser a classe atual (PicklingError)."""
    d = {campo.name: getattr(resultado, campo.name) for campo in fields(resultado)}
    if d["interpretacao"] is not None:
        d["interpretacao"] = d["interpretacao"].model_dump()
    if d["filtros"] is not None:
        d["filtros"] = asdict(d["filtros"])
    return d


def de_dict(d: dict):
    from src.rag.interpretar import Interpretacao
    from src.rag.pipeline import Resultado
    from src.retrieval.retriever import Filtros
    d = dict(d)
    if d.get("interpretacao") is not None:
        d["interpretacao"] = Interpretacao(**d["interpretacao"])
    if d.get("filtros") is not None:
        d["filtros"] = Filtros(**d["filtros"])
    return Resultado(**d)


def carregar(pergunta: str, ajustes: Optional[dict], pasta: Path = PASTA):
    arquivo = pasta / f"{chave(pergunta, ajustes)}.pkl"
    if not arquivo.exists():
        return None
    try:
        return de_dict(pickle.loads(arquivo.read_bytes()))
    except Exception:          # arquivo de uma versao antiga do codigo: ignora
        return None


def salvar(pergunta: str, ajustes: Optional[dict], resultado, pasta: Path = PASTA) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / f"{chave(pergunta, ajustes)}.pkl").write_bytes(pickle.dumps(para_dict(resultado)))


def quantas(pasta: Path = PASTA) -> int:
    return len(list(pasta.glob("*.pkl"))) if pasta.exists() else 0
