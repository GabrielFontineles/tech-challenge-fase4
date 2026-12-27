# Voz do Cliente: RAG sobre as avaliações da Olist

**FIAP Pós-Tech AI Scientist · Tech Challenge Fase 4**

**Equipe:** Gabriel Fontineles · Gabriel Kendy Sato · Josilene Oliveira Afonso · Katia Oliveira da Silva Costa · Yasmim de Oliveira Coelho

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

### Uma pergunta, passo a passo

Exemplo real: *"O que os clientes reclamaram da entrega no fim de 2017?"*

1. **Processamento da pergunta:** o Gemini devolve, em JSON validado, a consulta `"O que os clientes reclamaram da entrega?"` (o período sai do texto e vira filtro), os filtros `nota 1–2` e `período 2017-10 a 2017-12` e o tipo "o que os clientes dizem" (não é frequência).
2. **Representação vetorial:** a consulta vira um vetor de 768 dimensões com o `multilingual-e5-base`, com o prefixo `query:` que o modelo exige. As avaliações foram indexadas com o prefixo `passage:` (D7).
3. **Recuperação:** o ChromaDB devolve as 100 avaliações mais próximas **dentro dos filtros**, o BM25 devolve as 100 com mais palavras em comum, e o RRF funde as duas listas. Textos idênticos viram um só representante (D11).
4. **Seleção:** o reranker lê pergunta e avaliação juntas e fica com as 10 mais relevantes das 30 primeiras.
5. **Construção do contexto:** as 10 avaliações vão para o Gemini numeradas, cada uma com seus metadados, neste formato:
   ```
   [1] nota 1 | moveis_decoracao | SP | 2017-11 | entrega: atrasada
   Recebi uma mensagem de que houve um problema na entrega. Consultei o site e vi que os correios acusavam o não recebimento do produto. [...]

   [2] nota 1 | moveis_decoracao | MG | 2017-11 | entrega: atrasada
   Atraso na entrega sem dar satisfação ao cliente, que com certeza escolheu o produto com cuidado [...]
   ```
6. **Geração:** o Gemini responde só com base nesse contexto, citando `[n]` em cada afirmação. O código confere as citações, troca cada número pelo `review_id` e mostra os cartões das avaliações citadas.

Cada avaliação citada aparece num cartão que diz **por que ela foi recuperada**: a posição na busca semântica, no BM25 e na fusão e a nota do reranker. Nas perguntas de frequência, o cartão diz de qual tema é o exemplo.

![Cartões das avaliações citadas, com o tema de cada exemplo](images/08_app_cartoes.png)

## Preparação da base de conhecimento

O passo a passo está em `src/knowledge_base/build_knowledge_base.py`, e cada escolha, com números, em [`docs/decisoes_tecnicas.md`](docs/decisoes_tecnicas.md).

| Etapa | O que foi feito | Decisão |
|---|---|---|
| Seleção dos dados | Das 99.224 avaliações, 98.410 são únicas; 42.251 têm título ou comentário e viram documentos. As que só têm nota não podem servir de evidência. | D1, D4 |
| Limpeza dos textos | Limpeza leve: espaços, quebras de linha e caracteres de controle. Acentos, pontuação e o "não" ficam, porque carregam sentido para os embeddings. | D2 |
| Valores ausentes | Sem texto: fora da base (56.159). Sem título ou sem comentário: o documento usa o que existe. Sem data de entrega (1.869): situação "não entregue", nunca "no prazo". Sem categoria (1.116): "sem categoria", fora dos filtros de categoria. Nada é imputado. | D21 |
| Organização dos documentos | Um documento por avaliação (título + comentário), sem chunking: a mediana é de 9 palavras e o máximo, 48. Textos curtos e repetidos ficam, porque contam nas frequências. | D3, D6 |
| Metadados | Nota, mês da compra, estado, categoria, valor, frete e situação da entrega, para filtrar a busca e contextualizar cada evidência. | D5 |
| Embeddings | `intfloat/multilingual-e5-base` (768 dimensões, local), escolhido contra o e5-small num teste com pares de frases em português. | D7, D8 |
| Armazenamento e indexação | ChromaDB local, distância de cosseno, com os metadados filtráveis na própria busca vetorial; BM25 em memória para a busca por palavras. | D9, D10 |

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

### Respostas (36 perguntas, assistente completo; D18 e D22)

As 32 perguntas acima mais 4 perguntas sobre a loja que a base **não** responde.

| Métrica | Resultado |
|---|---|
| Perguntas fora do escopo recusadas | **6 de 6** |
| Perguntas sem evidência em que o sistema reconheceu o limite | **4 de 4** |
| Perguntas válidas recusadas por engano | **0 de 26** |
| Filtros extraídos totalmente corretos | 80,8% |
| Citações por resposta (inválidas) | 8,7 (0) |
| Afirmações sustentadas pelas avaliações citadas | **123 de 124** (99,2%) |
| Números fora da contagem nas perguntas de frequência | 0 |

A fidelidade é medida por um juiz (o próprio Gemini) que confere cada afirmação **só contra as avaliações citadas nela**. O erro mais comum é atribuir a várias avaliações algo que só parte delas diz. As respostas variam entre rodadas: nas três rodadas feitas, as afirmações sustentadas foram 115 de 117, 101 de 110 e 123 de 124. A última veio depois de reforçar no prompt a regra de não agrupar citações; é a que vale para a entrega, mas a variação mostra que o número não é exato (D22). Os erros de filtro são conservadores: em 5 perguntas, o modelo deixou de aplicar um filtro, e a busca acha as avaliações mesmo assim.

### O que os dados mostram (notebook 01 e D17)

- **Quem escreve é mais insatisfeito:** a nota 1 é 11,5% de todas as avaliações e 20,6% das que têm texto.
- **O atraso define a nota:** são 9% de avaliações negativas quando a entrega chega no prazo e 78% a 80% quando atrasa mais de uma semana.
- **Reclamações mais comuns** (10.854 avaliações com nota 1 ou 2): pedido não recebido (28,3%), reembolso ou cancelamento (10,9%), atraso (9,4%), entrega incompleta (8,6%) e atendimento (8,6%).
- **O status registrado não conta toda a história:** só 20,7% das reclamações de "não recebi" estão registradas como "não entregue". Por isso o assistente não usa o filtro de entrega em reclamações (D18).

## Quando não há evidência suficiente

O enunciado pede que o sistema reconheça três situações em vez de inventar uma resposta. Cada uma tem um tratamento próprio:

| Situação | O que o sistema faz | Resultado na avaliação |
|---|---|---|
| Pergunta fora do escopo ("Qual é a capital da França?") | O Gemini identifica na interpretação e o app recusa **sem buscar nem gerar** | 6 de 6 recusadas |
| Nenhuma avaliação relevante (filtros sem nenhuma avaliação, como Roraima + informática + 2016) | A busca volta vazia e o app responde "Não encontrei avaliações com esses filtros", **sem chamar o modelo para gerar** | 2 de 2 |
| Evidências insuficientes (assunto que as avaliações não tratam, como cashback ou Pix) | O Gemini é instruído a dizer que as avaliações não respondem e a marcar `sem_evidencia`; o app mostra um aviso. Na avaliação, as 2 perguntas foram recusadas como fora do escopo; nos [exemplos](docs/exemplos_respostas.md), a do cashback seguiu o caminho previsto (busca, resposta "as avaliações não mencionam" e aviso) | 2 de 2 |

A nota do reranker não decide a recusa: perguntas válidas e amplas recebem notas tão baixas quanto um pedido de poema (D15).

## Metadados e qualidade da recuperação (desafio adicional)

Cada avaliação carrega nota, mês da compra, estado, categoria e situação da entrega. O Gemini extrai da pergunta os filtros cabíveis ("reclamações" → nota 1 a 2; "fim de 2017" → outubro a dezembro de 2017), e eles são aplicados **dentro** da busca vetorial e do BM25. A busca só considera as avaliações que atendem aos filtros, em vez de filtrar depois e ficar com menos de 10 resultados.

Nas 21 perguntas de teste que têm filtro, a mesma busca (híbrida + bge) com e sem os filtros:

| | Precisão@10 | Acerto@1 | MRR |
|---|---|---|---|
| Com filtros de metadados | **0,814** | **0,810** | **0,905** |
| Sem filtros | 0,595 | 0,429 | 0,643 |

Parte do ganho é esperada, porque o critério de relevância exige a faixa de nota que o filtro aplica. Mas o efeito também aparece no conteúdo: em "Quais são as críticas à qualidade do material?", sem o filtro de nota entram avaliações nota 5 como "Material de qualidade." e "O material é de qualidade.", que falam do assunto mas não são críticas. Dois cuidados vieram da avaliação: o período sai do texto da busca e fica só no filtro, e a categoria fica nos dois (D14); e o filtro de entrega só é usado quando a pergunta trata da situação registrada do pedido, porque 79% das reclamações de "não recebi" não estão registradas como não entregues (D18).

## Exemplos de perguntas e respostas

O arquivo [`docs/exemplos_respostas.md`](docs/exemplos_respostas.md) traz respostas reais do assistente para as perguntas do próprio enunciado: as cinco de "Exemplos de exploração" (reclamações, entrega, elogios, insatisfação e evidências sobre prazo), duas do desafio de metadados e os dois casos de limite. Cada uma mostra como a pergunta foi entendida, a resposta e as avaliações citadas, com o motivo de cada uma ter sido recuperada. O arquivo é gerado por `python src/rag/gerar_exemplos.py`, sem edição manual.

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
python src/rag/gerar_exemplos.py              # regenera docs/exemplos_respostas.md (~18 chamadas)
python -m pytest -q                           # 58 testes, com modelo de linguagem falso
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
data/avaliacao/             36 perguntas de teste com critérios de relevância
notebooks/                  análise exploratória dos textos
reports/                    resultados das avaliações
docs/decisoes_tecnicas.md   22 decisões (D1 a D22), com alternativas e números
docs/exemplos_respostas.md  respostas reais para as perguntas do enunciado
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
