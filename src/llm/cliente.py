"""Camada de acesso ao modelo de linguagem.

O resto do projeto so conhece a funcao `gerar_json(sistema, usuario, esquema)`, que
devolve um objeto Pydantic validado. Trocar de provedor e trocar esta funcao
(decisao D16). A chave da API vem da variavel de ambiente GEMINI_API_KEY, que pode
ficar num arquivo .env na raiz do projeto (o .env nao vai para o Git).
"""

import os
import time
from typing import Callable, Type, TypeVar

from pydantic import BaseModel

from src.config import LLM_MODELO, LLM_PROVEDOR, LLM_TEMPERATURA

M = TypeVar("M", bound=BaseModel)
GeradorJson = Callable[[str, str, Type[M]], M]


def _carregar_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def cliente_gemini(modelo: str | None = None, tentativas: int = 5) -> GeradorJson:
    """Cria a funcao gerar_json usando a API do Gemini."""
    from google import genai
    from google.genai import types

    _carregar_env()
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        raise RuntimeError("Defina GEMINI_API_KEY no arquivo .env (veja .env.example).")
    cliente = genai.Client(api_key=chave)
    modelo = modelo or os.environ.get("LLM_MODELO", LLM_MODELO)

    def gerar_json(sistema: str, usuario: str, esquema: Type[M]) -> M:
        config = types.GenerateContentConfig(
            system_instruction=sistema,
            temperature=LLM_TEMPERATURA,
            response_mime_type="application/json",
            response_json_schema=esquema.model_json_schema(),
        )
        for tentativa in range(tentativas):
            try:
                resposta = cliente.models.generate_content(model=modelo, contents=usuario, config=config)
                return esquema.model_validate_json(resposta.text)
            except Exception as erro:   # limite de requisicoes, rede ou JSON invalido
                if tentativa == tentativas - 1:
                    raise
                print(f"  aviso: {type(erro).__name__}, tentando de novo...")
                time.sleep(10 * (tentativa + 1))   # 10, 20, 30, 40 s: o 503 de alta demanda passa

    return gerar_json


def criar_cliente() -> GeradorJson:
    _carregar_env()
    provedor = os.environ.get("LLM_PROVEDOR", LLM_PROVEDOR)
    if provedor == "gemini":
        return cliente_gemini()
    raise ValueError(f"provedor de LLM nao suportado: {provedor}")
