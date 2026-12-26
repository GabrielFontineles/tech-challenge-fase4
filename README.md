# Voz do Cliente: RAG sobre as avaliações da Olist

**FIAP Pós-Tech AI Scientist · Tech Challenge Fase 4** · Gabriel Fontineles

[![Testes](https://github.com/GabrielFontineles/tech-challenge-fase4/actions/workflows/testes.yml/badge.svg)](https://github.com/GabrielFontineles/tech-challenge-fase4/actions/workflows/testes.yml)

Um assistente que responde, em linguagem natural, perguntas sobre o que os clientes da Olist escreveram nas avaliações, com cada afirmação ligada às avaliações que a sustentam:

> *"Quais são as reclamações mais comuns?"* · *"O que os clientes reclamaram da entrega no fim de 2017?"* · *"O que os clientes de cama, mesa e banho mais elogiam?"*

📹 **Vídeo de demonstração:** _(link a incluir)_

![Resposta do assistente para "quais são as reclamações mais comuns?" com a categoria brinquedos](images/07_app_resposta.png)

---

## O problema

A Olist tem cerca de 100 mil pedidos com avaliações (2016 a 2018). A nota de 1 a 5 diz **se** o cliente ficou satisfeito. O texto diz **por quê**, mas 42 mil textos não se leem à mão. Um gestor quer perguntar "do que os clientes reclamam?" ou "o que mudou no fim de 2017?" e receber uma resposta curta, verificável e honesta sobre os limites dos dados.

## A solução

Um sistema de **RAG** (geração aumentada por recuperação) com três etapas, todas visíveis na interface:

```mermaid
flowchart LR
    P[Pergunta] --> I["1. Interpretar<br/>(Gemini)<br/>escopo · filtros · consulta · frequência?"]
    I -->|fora do escopo| R0[Recusa, sem buscar]
    I --> B["2. Buscar<br/>semântica e5 + BM25<br/>fusão RRF + filtros"]
    B --> RR["Reranker<br/>bge-reranker-v2-m3<br/>30 → 10"]
    I -->|frequência| T["Contagem de temas<br/>em toda a base filtrada<br/>+ 2 exemplos por tema"]
    RR --> G["3. Responder<br/>(Gemini)<br/>citações [n] → review_id"]
    T --> G
    G --> A[Resposta citada<br/>+ cartões das avaliações]
```

1. **Interpretar:** o Gemini decide se a pergunta é sobre as avaliações (se não for, o assistente recusa sem buscar), extrai filtros (nota, categoria, estado, período, situação da entrega), reescreve a consulta sem o período e diz se a pergunta é de frequência ("o que é mais comum"). O código confere tudo o que ele devolve.
2. **Buscar:** busca híbrida, com embeddings multilíngues (`intfloat/multilingual-e5-base`, no ChromaDB) e BM25, fundidos por RRF e com os filtros aplicados. Um *cross-encoder* (`BAAI/bge-reranker-v2-m3`) reordena os 30 primeiros e fica com 10. Nas perguntas de frequência, os temas são **contados em todas as avaliações** que atendem aos filtros, porque 10 exemplos não permitem contar.
3. **Responder:** o Gemini recebe as avaliações numeradas e responde citando `[n]`. O código troca cada número pelo ID da avaliação e remove citações a números inexistentes. Nas respostas comuns ele não pode dar porcentagens; nas de frequência, só pode usar os números da contagem.

Cada avaliação citada aparece num cartão que diz **por que ela foi recuperada**: a posição na busca semântica, no BM25 e na fusão e a nota do reranker. Nas perguntas de frequência, o cartão diz de qual tema é o exemplo.

![Cartões das avaliações citadas, com o tema de cada exemplo](images/08_app_cartoes.png)

## Resultados

### Busca (32 perguntas de teste, 26 no escopo; D12 a D14)

| Configuração | Precisão@10 | Acerto@1 | MRR | Tempo |
|---|---|---|---|---|
| Só BM25 | 0,519 | 0,577 | 0,718 | 0,2 s |
| Só semântica | 0,650 | 0,654 | 0,782 | 0,2 s |
| Híbrida (RRF) | 0,723 | 0,731 | 0,828 | 0,2 s |
| Híbrida + reranker minilm | 0,765 | **0,885** | **0,936** | 0,4 s |
| **Híbrida + reranker bge** (padrão) | **0,842** | 0,846 | 0,923 | 2,9 s |

O reranker corrige os erros da busca híbrida: uma palavra genérica que arrastava o BM25 ("pedidos", de 0,4 para 0,9) e um desvio de tema ("tempo", de 0,3 para 0,6).

### Respostas (as mesmas 32 perguntas, assistente completo; D18)

| Métrica | Resultado |
|---|---|
| Perguntas fora do escopo recusadas | **6 de 6** |
| Perguntas válidas recusadas por engano | **0 de 26** |
| Filtros extraídos totalmente corretos | 88,5% |
| Citações por resposta (inválidas) | 8,7 (0) |
| Afirmações sustentadas pelas avaliações citadas | **115 de 117** |
| Números fora da contagem nas perguntas de frequência | 0 |

A fidelidade é medida por um juiz (o próprio Gemini) que confere cada afirmação **só contra as avaliações citadas nela**. Uma leitura manual de 4 respostas encontrou 1 generalização que o juiz deixou passar. Por isso os 98% são um teto, e o erro mais comum é atribuir a várias avaliações algo que só parte delas diz.

### O que os dados mostram (notebook 01 e D17)

- **Quem escreve é mais insatisfeito:** a nota 1 é 11,5% de todas as avaliações e 20,6% das que têm texto.
- **O atraso define a nota:** são 9% de avaliações negativas quando a entrega chega no prazo e 78% a 80% quando atrasa mais de uma semana.
- **Reclamações mais comuns** (10.854 avaliações com nota 1 ou 2): pedido não recebido (28,3%), reembolso ou cancelamento (10,9%), atraso (9,4%), entrega incompleta (8,6%) e atendimento (8,6%).
- **O status registrado não conta toda a história:** só 20,7% das reclamações de "não recebi" estão registradas como "não entregue". Por isso o assistente não usa o filtro de entrega em reclamações (D18).

## Como rodar

Requisitos: Python 3.10 ou mais recente (desenvolvido no 3.14), alguns GB livres para os modelos (o reranker sozinho tem 2,3 GB) e uma chave gratuita do Gemini.

```bash
git clone https://github.com/GabrielFontineles/tech-challenge-fase4.git
cd tech-challenge-fase4
python -m pip install -r requirements.txt
```

1. **Dados:** baixe o dataset do Kaggle e descompacte em `data/raw/` (passo a passo em [`data/README.md`](data/README.md)).
2. **Base de conhecimento:** limpa e junta os textos com os metadados.
   ```bash
   python src/knowledge_base/build_knowledge_base.py
   ```
3. **Índice vetorial** (cerca de 11 min na CPU): gera os embeddings e grava no ChromaDB.
   ```bash
   python src/indexing/build_index.py
   ```
4. **Chave do Gemini:** crie uma em <https://aistudio.google.com/apikey>, copie `.env.example` para `.env` e preencha `GEMINI_API_KEY`. O `.env` não vai para o Git.
5. **App:**
   ```bash
   python -m streamlit run app.py
   ```
   A primeira pergunta carrega os modelos (cerca de 30 s; na primeira execução, o reranker de 2,3 GB é baixado). As seguintes levam cerca de 10 a 20 s, a maior parte esperando o Gemini. O **modo demonstração**, na barra lateral, guarda as respostas e as reaproveita sem chamar o Gemini, útil quando o nível gratuito está instável.

Também dá para perguntar pelo terminal e reproduzir as avaliações:

```bash
python src/rag/perguntar.py "Quais são as reclamações mais comuns?"
python src/evaluation/avaliar_busca.py        # métricas da busca (sem LLM)
python src/evaluation/avaliar_respostas.py    # métricas das respostas (~85 chamadas ao Gemini)
python -m pytest -q                           # 56 testes, com modelo de linguagem falso
```

## Estrutura

```
app.py                      interface Streamlit
src/
  knowledge_base/           base de conhecimento e temas pré-calculados
  indexing/                 embeddings e índice ChromaDB
  retrieval/                busca híbrida, filtros e reranker
  llm/                      acesso ao Gemini (provedor isolado)
  rag/                      interpretar → buscar → responder
  evaluation/               avaliação da busca e das respostas
  app/                      funções de apoio da interface
data/avaliacao/             32 perguntas de teste com critérios de relevância
notebooks/                  análise exploratória dos textos
reports/                    resultados das avaliações
docs/decisoes_tecnicas.md   20 decisões (D1 a D20), com alternativas e números
tests/                      testes automatizados
```

## Decisões técnicas

Cada escolha está em [`docs/decisoes_tecnicas.md`](docs/decisoes_tecnicas.md), com o motivo, as alternativas e os números que a sustentam. Os principais pontos:

- **Sem chunking:** as avaliações têm mediana de 9 palavras e no máximo 48, então cada uma é um documento.
- **Busca híbrida (D10):** os embeddings captam o tema, mas mal a polaridade ("chegou rápido" e "não chegou" ficam próximos, D8), e o BM25 compensa com as palavras exatas.
- **Reranker escolhido por avaliação (D14):** o bge foi 0,08 melhor que o minilm em precisão, custando cerca de 2,5 s a mais por busca.
- **Recusa decidida pelo modelo de linguagem, não pela nota do reranker (D15):** perguntas válidas e amplas recebem notas tão baixas quanto um pedido de poema.
- **Temas pré-calculados para frequência (D17):** 19 temas por palavras-chave, com a precisão estimada por amostra.

## Limitações

- **Quem escreve é mais insatisfeito.** As contagens descrevem quem deixou texto, não todos os clientes, e o app avisa isso em toda resposta de frequência.
- **Temas por palavras-chave** acham a maioria das menções, mas não todas: 26,9% das avaliações negativas não caem em nenhum tema, e há marcações erradas (acerto de 10 a 12 por amostra de 12).
- **Avaliação com o próprio modelo como juiz:** a fidelidade medida é um teto. O conjunto de teste tem 32 perguntas, escritas pelo autor.
- **Dados de 2016 a 2018**, de um único marketplace. Os nomes das lojas aparecem anonimizados pela Olist (por exemplo, "lannister" e "targaryen").
- **Nível gratuito do Gemini:** erros 503 por alta demanda são frequentes, e o cliente tenta de novo até 5 vezes com espera crescente.

## Tecnologias

Python · pandas · sentence-transformers (`multilingual-e5-base`, `bge-reranker-v2-m3`) · ChromaDB · rank-bm25 · Google Gemini (`google-genai`) · Pydantic · Streamlit · pytest
