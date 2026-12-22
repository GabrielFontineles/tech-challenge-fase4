"""Cria o assistente usado pelo app. Separado para os testes trocarem por um falso."""


def criar_assistente():
    from src.rag.pipeline import Assistente
    return Assistente()
