# Decisões técnicas

Registro das principais decisões do projeto, com o motivo e as alternativas consideradas.

## D1 — Seleção das avaliações

- **Decisão:** a base de conhecimento usa só as avaliações com título ou comentário. As que têm apenas a nota ficam de fora.
- **Motivo:** o RAG recupera e cita texto. Uma avaliação sem texto não pode servir de evidência.
- **Resultado:** das 98.410 avaliações únicas, 42.251 viram documentos: 40.518 com comentário e 1.733 só com título.
- **Consequência:** a base descreve quem escreveu, e quem escreve é mais insatisfeito. A nota 1 é 11,5% de todas as avaliações, mas 20,6% das que têm texto. Contagens tiradas da base de conhecimento super-representam reclamações, e as respostas sobre frequência precisam dizer isso.

## D2 — Limpeza leve do texto

- **Decisão:** normalizar quebras de linha e espaços e remover caracteres de controle e textos só de pontuação. Acentos, maiúsculas e pontuação são mantidos.
- **Motivo:** o modelo de embeddings é multilíngue e foi treinado com texto natural. Remover acentos ou pontuação tira pistas de sentido ("não" contra "nao", "!!!"). O texto também é mostrado ao usuário como evidência e deve aparecer como o cliente escreveu.
- **Alternativa descartada:** pré-processamento clássico (minúsculas, remoção de stopwords, stemming). Ajuda modelos de bag-of-words, mas prejudica embeddings, e o "não" é uma stopword comum que inverte o sentido de uma reclamação.

## D3 — Título e comentário no mesmo documento

- **Decisão:** cada avaliação vira um documento com título e comentário juntos.
- **Motivo:** os títulos são curtos e resumem o sentimento ("Péssimo", "Recomendo"). Junto do comentário, reforçam o tema. Sozinhos, seriam documentos pobres demais para a busca.

## D4 — Avaliação ligada a mais de um pedido

- **Decisão:** manter uma linha por `review_id`, com o primeiro pedido, e registrar quantos pedidos estavam ligados.
- **Motivo:** na base da Olist, 789 `review_id` aparecem em mais de um pedido (1.603 linhas), e em todos os casos as cópias têm nota, título e comentário idênticos. Sem essa regra, a mesma avaliação apareceria várias vezes na recuperação e inflaria as contagens. Já os 547 pedidos com mais de uma avaliação diferente mantêm todas, porque são opiniões distintas.

## D5 — Metadados de cada avaliação

- **Decisão:** juntar a nota, a data da compra, o estado do cliente, a categoria principal do pedido, o valor, o frete e a situação da entrega.
- **Atraso:** data de entrega ao cliente contra a data estimada. Pedido não entregue fica **sem valor**, e não "no prazo", porque não há como saber.
- **Categoria:** a mais frequente entre os itens do pedido, em português e em inglês. O número de categorias diferentes também é guardado.
- **Motivo:** os metadados permitem filtrar a busca ("reclamações de entrega em avaliações com nota baixa") e conferir afirmações. Se o cliente diz que o produto atrasou, o campo de atraso mostra se isso aconteceu.

## D6 — Textos curtos e repetidos ficam na base

- **Decisão:** manter as avaliações curtas e as de texto repetido. Elas ficam marcadas nas colunas `n_palavras` e `texto_repetido`.
- **Dados:** 8.395 documentos (20%) têm até 3 palavras, e 6.799 repetem o texto de outra avaliação. Os mais comuns são "muito bom" (469), "bom" (417) e "recomendo" (368).
- **Motivo:** são opiniões reais e contam nas perguntas sobre elogios e satisfação. Removê-las distorceria a frequência.
- **Cuidado na recuperação:** textos genéricos se parecem com muitas perguntas e podem ocupar os primeiros resultados sem trazer informação. A busca deve priorizar avaliações mais informativas, por exemplo agrupando textos idênticos e contando as ocorrências, em vez de repetir o mesmo texto como evidência.

## D7 — Modelo de embeddings: multilingual-e5-base

- **Decisão:** usar o `intfloat/multilingual-e5-base`, rodando localmente.
- **Teste:** `src/indexing/medir_embeddings.py` comparou o modelo `small` e o `base` em 500 avaliações e em 4 pares de frases. Cada par tem uma pergunta, uma avaliação de mesmo sentido e uma de sentido diferente.

| Modelo | Tempo por avaliação | Base inteira | Pares corretos |
|---|---|---|---|
| multilingual-e5-small | 4,4 ms | ~3 min | 3 de 4 |
| multilingual-e5-base | 15,2 ms | ~11 min | 4 de 4 |

- **Motivo:** o `base` acertou os 4 pares e, em 3 deles, separou melhor as frases. Os 11 minutos rodam uma vez só, então o custo extra é pequeno.
- **Ressalva:** 4 pares não provam nada sozinhos. A escolha será confirmada pelo conjunto de perguntas de teste da recuperação.
- **Alternativa descartada:** embeddings por API. Indexar 42 mil textos esbarraria nos limites do nível gratuito e tornaria a base dependente de rede e de chave.

## D8 — Embeddings captam o tema, mas não a polaridade

- **Achado:** nos pares de teste, a diferença entre a frase certa e a de sentido oposto foi mínima. Para "não recebi o produto", o modelo `base` deu 0,879 para "nao recebi meu pedido" e 0,877 para "produto chegou antes do prazo". As duas falam de entrega, e o embedding as vê como quase iguais, mesmo tendo sentidos opostos.
- **Consequências para o projeto:**
  - **Busca híbrida:** a busca por palavra-chave (BM25) entra para reforçar termos decisivos como "não recebi".
  - **Filtro por nota:** perguntas sobre reclamações filtram as notas baixas, e perguntas sobre elogios, as altas. A nota separa a polaridade melhor do que o embedding.
  - **Reranker:** um modelo que lê a pergunta e a avaliação juntas (cross-encoder) reordena os primeiros resultados. Ele costuma distinguir melhor o sentido do que a comparação de vetores.
  - **Abstenção:** as similaridades ficam numa faixa estreita (0,81 a 0,90 nos testes). Um limiar fixo de similaridade não serve para decidir se há evidência suficiente, e a decisão precisa usar a pontuação do reranker.

## D9 — Banco vetorial: ChromaDB local

- **Decisão:** guardar os embeddings no ChromaDB, em disco (`data/index/chroma`), com distância de cosseno e os metadados de cada avaliação.
- **Motivo:** roda localmente, sem servidor nem conta, e filtra por metadados na própria busca vetorial (nota, entrega, categoria, estado e período). Com 42 mil documentos, a busca leva frações de segundo.
- **Detalhe:** o ChromaDB só compara números em filtros de intervalo. Por isso o mês da compra também é gravado como número (`ano_mes_num`, por exemplo 201803).
- **Reprodutibilidade:** os vetores ficam salvos em `data/index/embeddings.npy`. O índice pode ser recriado em cerca de um minuto, sem recalcular os embeddings (`build_index.py --reusar`).
- **Alternativa descartada:** FAISS. É mais rápido em bases muito grandes, mas não filtra por metadados, e isso teria de ser feito à parte.

## D10 — Busca híbrida com Reciprocal Rank Fusion

- **Decisão:** cada pergunta roda duas buscas com os mesmos filtros, uma semântica (embeddings) e uma por palavra-chave (BM25 sobre o texto sem acentos). As duas listas de 100 candidatos são fundidas por Reciprocal Rank Fusion (RRF), em que cada avaliação soma 1 / (60 + posição) em cada lista.
- **Motivo:** as buscas se complementam. A semântica encontra paráfrases ("o pedido demorou muito" para "entrega atrasada"), mas mal distingue polaridade (D8). O BM25 encontra termos decisivos ("não recebi"), com ou sem acento. O RRF usa só as posições, então as escalas diferentes (cosseno e BM25) não precisam ser calibradas, e quem aparece bem nas duas listas sobe.
- **Textos idênticos:** são agrupados no resultado, que mostra quantas avaliações têm o mesmo texto (D6). Isso evita dez resultados iguais a "não recebi o produto" e preserva a informação de frequência. O agrupamento acontece na busca, e não no índice, para que cada avaliação mantenha os próprios metadados nos filtros.

## D11 — Textos repetidos e diversidade na busca

- **Problema 1, repetidos ocupando a lista:** na pergunta "não recebi o produto", ~104 avaliações dizem exatamente isso. Elas ocupavam a lista de 100 candidatos da busca semântica e, depois de agrupadas, viravam um único resultado. A busca semântica contribuía com 1 avaliação.
- **Correção 1:** cada busca pede 5 vezes mais resultados e mantém os 100 primeiros **textos diferentes**.
- **Problema 2, fusão por avaliação e não por texto:** as duas buscas podiam guardar avaliações diferentes com o mesmo texto. Na fusão, contavam como duas avaliações, cada uma pontuando numa lista só, e a pontuação combinada se perdia. O texto mais comum ("não recebi o produto", 104 avaliações) caiu para fora do top 10.
- **Correção 2:** cada texto tem um representante, escolhido entre as avaliações que passam nos filtros. As duas buscas usam o mesmo representante, e a fusão soma os pontos das duas listas. Com isso, "não recebi o produto" voltou ao 1º lugar, com posição 1 na semântica e 13 no BM25, e o resultado mostra quantas avaliações têm cada texto (104, 44, 15...). Um teste cobre os dois problemas.
- **Diversificação com MMR:** o resultado final passa pelo *Maximal Marginal Relevance*. Cada posição recebe a avaliação que maximiza `λ × relevância − (1 − λ) × semelhança com as já escolhidas`. Como os embeddings E5 ficam numa faixa estreita de similaridade (D8), a semelhança é reescalada para 0–1 entre os candidatos.
- **O que o teste com os vetores reais mostrou:** para "não recebi o produto", com λ = 0,7 ou 0,5, o MMR apenas reordena os mesmos resultados, porque os 100 candidatos são todos variações da mesma reclamação. Com λ = 0,3, aparecem desdobramentos (entrega parcial, produto diferente do anúncio).
- **Risco encontrado nos testes:** numa base pequena, com λ = 0,5, o MMR trocou uma avaliação relevante ("não recebi o produto") por uma irrelevante ("muito bom"), só por ser diferente. A relevância vinda da fusão RRF fica numa faixa estreita (a última posição ainda vale cerca de 45% da primeira), e a penalidade de redundância vence. Em perguntas amplas, isso trocaria evidência boa por evidência fora do tema.
- **Decisão:** o MMR fica implementado e testado, mas **desligado por padrão**. Ele será reavaliado com o reranker, cuja nota de relevância é mais adequada para equilibrar com a diversidade, e o λ será escolhido pelo conjunto de perguntas de teste. Ajustar olhando uma pergunta só seria sobreajuste.
- **Comparação:** `buscar.py --diversificar` liga o MMR, para comparar com a ordem da fusão.

## D12 — Avaliação da recuperação com perguntas de teste

- **Decisão:** medir a busca com um conjunto fixo de 32 perguntas (`data/avaliacao/perguntas_teste.json`): 26 no escopo, escritas como um gestor perguntaria e cobrindo os temas da análise exploratória (não recebimento, atraso, entrega incompleta, produto errado, defeito, qualidade, rapidez, nota fiscal, atendimento, reembolso, embalagem, tamanho, autenticidade, frete, preço, troca, transportadora), e 6 fora do escopo, guardadas para testar a abstenção na etapa de geração.
- **Variações:** algumas perguntas são paráfrases que não usam as palavras do padrão ("Clientes que compraram vários itens e receberam só uma parte"), e várias usam filtros de nota, entrega, período e categoria.
- **Critério de relevância:** uma avaliação é relevante se o texto, sem acentos e em minúsculas, contém um dos padrões dos temas da pergunta e a nota está na faixa pedida. Os padrões foram calibrados na base: cada pergunta tem de centenas a milhares de avaliações relevantes.
- **Métricas:** precisão@10, acerto@1, acerto@5, MRR e diversidade (1 − similaridade média entre os resultados).
- **Comparação:** cinco configurações sobre as mesmas perguntas: só semântica, só BM25, híbrida, e híbrida com MMR (λ = 0,7 e 0,5).
- **Viés conhecido:** o critério por padrões favorece a busca por palavra-chave e não reconhece paráfrases fora dos padrões. Uma avaliação como "o pedido nunca apareceu" é relevante para "não recebi", mas pode não casar com o padrão. As métricas servem para **comparar configurações** entre si, e não como medida absoluta. Os resultados de cada pergunta ficam salvos em `reports/avaliacao_busca_resultados.csv` para inspeção manual.
- **Ajuste do critério:** a inspeção da primeira rodada mostrou dois padrões incompletos. `qualidade_boa` não reconhecia o plural ("produtos de qualidade") e `atraso` não reconhecia "não cumpre os prazos" nem "não entregam no prazo". Os padrões foram ampliados (34 e 56 avaliações a mais) **antes** de comparar novas configurações, e todas as configurações foram medidas de novo com o mesmo critério.
- **Alternativa descartada:** rotular à mão as avaliações relevantes de cada pergunta. Seria mais preciso, mas inviável com milhares de candidatas. A qualidade das respostas finais será avaliada na etapa de geração.

## D13 — Resultados da avaliação da recuperação

26 perguntas no escopo, 10 primeiros resultados, critério da D12:

| Configuração | Precisão@10 | Acerto@1 | Acerto@5 | MRR | Diversidade |
|---|---|---|---|---|---|
| Só semântica | 0,658 | 0,692 | 0,962 | 0,811 | 0,087 |
| Só BM25 | 0,523 | 0,577 | 0,885 | 0,729 | 0,100 |
| **Híbrida** | **0,727** | **0,769** | **1,000** | **0,847** | 0,091 |
| Híbrida + MMR (λ = 0,7) | 0,677 | 0,769 | 0,962 | 0,845 | 0,101 |
| Híbrida + MMR (λ = 0,5) | 0,612 | 0,769 | 0,885 | 0,833 | 0,120 |

- **A busca híbrida é a melhor em todas as métricas de relevância.** Em todas as 26 perguntas, há ao menos uma avaliação relevante entre as 5 primeiras. O resultado é robusto ao viés do critério: o critério favorece o BM25, e mesmo assim o BM25 sozinho ficou em último.
- **As buscas se complementam.** A semântica vence nas paráfrases ("pedidos que chegaram incompletos": 0,9 contra 0,2 do BM25). O BM25 vence quando a pergunta tem um termo decisivo que o embedding confunde ("atendimento": 0,7 contra 0,0 da semântica).
- **O MMR fica desligado.** Ele reduz a precisão (de 0,727 para 0,677 e 0,612) e aumenta pouco a diversidade (de 0,091 para 0,120). Isso encerra a questão deixada em aberto na D11.

**Análise dos erros** (inspeção de `reports/avaliacao_busca_resultados.csv`):

| Tipo de erro | Exemplo | Efeito |
|---|---|---|
| Palavra genérica arrasta o BM25 | "Há reclamações de pedidos que chegaram incompletos?" trouxe "Meus pedidos não foram entregues" pela palavra "pedidos" | Híbrida 0,4, contra 0,9 da semântica |
| A semântica se prende a uma palavra da pergunta | "Como os clientes **avaliam** o atendimento" trouxe "como vou **avaliar** se não recebi o produto" | Semântica 0,0 |
| Desvio para um tema secundário | "pararam de funcionar pouco **tempo** depois" trouxe reclamações sobre **tempo** de entrega | Híbrida 0,3 |
| O critério deixa passar acertos | Paráfrases fora dos padrões ("o pedido nunca apareceu") | A precisão real é maior que a medida |

- **Próximo passo:** os três primeiros erros vêm de comparar palavras ou vetores de forma isolada. Um reranker (cross-encoder), que lê a pergunta e a avaliação juntas, é a técnica indicada para corrigi-los. Ele será medido com este mesmo conjunto de perguntas.

## D14 — Reranker (cross-encoder)

- **Decisão:** a busca híbrida passa a ter um reranker. Ele lê a pergunta junto com cada um dos 30 primeiros candidatos da fusão e os reordena pela relevância. O padrão é o `BAAI/bge-reranker-v2-m3`.
- **Alternativas:** o `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, treinado no MS MARCO traduzido (com português), com 471 MB, contra 2,27 GB do bge.

| Configuração | Precisão@10 | Acerto@1 | Acerto@5 | MRR | Tempo por busca |
|---|---|---|---|---|---|
| Híbrida (D13) | 0,723 | 0,731 | 1,000 | 0,828 | ~0,2 s |
| Híbrida + minilm | 0,765 | **0,885** | 1,000 | **0,936** | ~0,45 s |
| **Híbrida + bge** | **0,842** | 0,846 | 1,000 | 0,923 | ~3 s |

- **Motivo:** o bge sobe a precisão de 0,723 para 0,842 e corrige os erros da D13: "pedidos que chegaram incompletos" vai de 0,4 para 0,9 e "pararam de funcionar pouco tempo depois" de 0,3 para 0,6. O minilm acerta mais o primeiro resultado, mas a resposta do RAG usa os 10 primeiros, e aí o bge é claramente melhor.
- **Custo:** cerca de 3 segundos por busca no processador, aceitável para um assistente de análise. Se o tempo virar problema, a alternativa é o minilm, ou reavaliar menos candidatos.
- **O período sai da pergunta.** Na primeira rodada, a pergunta "reclamações da entrega no fim de 2017" caiu de 0,8 para 0,3 com o bge: com o período já aplicado como filtro, o reranker passou a preferir avaliações que só citam datas de 2017. A busca agora recebe a pergunta sem o período (campo `consulta` no conjunto de teste), e a precisão voltou a 0,7. O extrator de filtros fará o mesmo.
- **A categoria fica na pergunta.** O mesmo teste com a categoria piorou "o que os clientes de cama, mesa e banho mais elogiam" (de 0,7 para 0,3): sem a categoria, vieram elogios genéricos ("Produtos excelente") em vez de elogios ao produto ("ficou perfeita na minha cama"). A categoria descreve o assunto; o período, não.
- **Os números da D13 mudaram um pouco** (híbrida de 0,727 para 0,723) porque a pergunta do período mudou. A comparação acima usa o mesmo conjunto para todas as configurações.

## D15 — A nota do reranker não detecta perguntas fora do escopo

- **Achado:** a maior nota do bge nas 6 perguntas fora do escopo ficou entre 0,000 e 0,070. Nas 26 do escopo, a mediana foi 0,81, mas perguntas amplas ficaram mais baixas que algumas fora do escopo: "principais reclamações sobre produtos de informática" teve 0,004, e "Escreva um poema sobre o mar" teve 0,070.
- **Motivo:** o reranker mede se uma avaliação responde à pergunta sozinha. Uma pergunta ampla ("quais as principais reclamações") é respondida pelo conjunto das avaliações, não por uma delas.
- **Decisão:** a abstenção não usa um corte nessa nota. Quem decide se a pergunta é sobre as avaliações é o modelo de linguagem, na mesma etapa que extrai os filtros. A nota do reranker vira um sinal de evidência fraca, mostrado junto da resposta.

## D16 — Geração da resposta com o modelo de linguagem

- **Decisão:** o modelo de linguagem é o Gemini (`gemini-3.5-flash-lite`) no nível gratuito, chamado duas vezes por pergunta: uma para interpretar a pergunta e outra para responder. As duas chamadas pedem JSON com esquema definido (Pydantic), e o resultado é validado antes de ser usado.
- **Motivo da escolha do modelo:** o nível gratuito não exige cartão, e o Flash-Lite tem o maior limite diário de requisições, o que permite rodar a avaliação das respostas sem estourar a cota. O modelo pode ser trocado pela variável de ambiente `LLM_MODELO`, e o provedor fica isolado em `src/llm/cliente.py`.
- **Interpretação da pergunta:** o modelo decide se a pergunta está no escopo (D15), extrai os filtros (nota, entrega, categoria, estado, período) e reescreve a consulta sem o período (D14). Tudo é conferido no código: categorias e estados que não existem, notas fora de 1 a 5 e períodos inválidos são descartados. Fora do escopo, o assistente se abstém sem buscar.
- **Citações:** as avaliações vão para o modelo numeradas de [1] a [10], com nota, categoria, estado, mês e entrega. O modelo cita os números, que são trocados pelos IDs das avaliações. Citações a números inexistentes são removidas e contadas, para medir na avaliação das respostas.
- **Sem porcentagens:** como a base super-representa clientes insatisfeitos (D1), o modelo é instruído a não dar porcentagens nem dizer o que "a maioria" pensa. Perguntas de frequência terão um tratamento próprio.
- **Evidência fraca:** o aviso de que as avaliações não respondem bem à pergunta vem do próprio modelo (campo `sem_evidencia`), não da nota do reranker. O primeiro teste com o limite de 0,1 na nota mostrou por quê: "o que os clientes de cama, mesa e banho mais elogiam" teve nota máxima 0,02 e mesmo assim recebeu uma resposta correta, com 7 elogios citados ("ficou perfeita na minha cama"). A nota continua registrada para a avaliação das respostas.
- **Primeiro teste com o Gemini:** "reclamações da entrega no fim de 2017" virou a consulta "O que os clientes reclamaram da entrega?" com nota 1–2, entrega atrasada ou não entregue e período 2017-10 a 2017-12, e a resposta citou 8 avaliações. "Qual é a capital da França?" foi recusada sem busca. Uma falha temporária do servidor (`ServerError`) foi resolvida pela nova tentativa automática.
- **Chave da API:** lida da variável `GEMINI_API_KEY`, num arquivo `.env` que o `.gitignore` já exclui. O `.env.example` mostra o formato.

## D17 — Temas pré-calculados para perguntas de frequência

- **Problema:** perguntas como "quais as reclamações mais comuns?" não podem ser respondidas com as 10 avaliações recuperadas, porque 10 exemplos não permitem contar.
- **Decisão:** cada avaliação da base é marcada com os 19 temas da avaliação da busca (D12), pelos mesmos padrões de texto. Um teste garante que os padrões continuam iguais nos dois lugares. Quando o Gemini indica que a pergunta é de frequência, os temas são contados em todas as avaliações que atendem aos filtros, e a contagem vai para o modelo junto com as 10 avaliações, que servem de exemplo. A marcação é feita uma vez, ao abrir o assistente (cerca de 2 s).
- **Números só da contagem:** nas perguntas de frequência, o modelo pode usar percentuais, mas somente os da tabela. O aviso de que a contagem vem de palavras-chave e considera só quem escreveu é acrescentado pelo código ao fim da resposta, sempre com o mesmo texto.
- **Primeiro teste com o Gemini:** "quais são as reclamações mais comuns?" foi reconhecida como pergunta de frequência, com filtro de nota 1 a 2, e a resposta usou os números da tabela citando exemplos. Mas as respostas vinham sem acentos ("informatica", "rapida"): o modelo imitava os prompts, escritos sem acento. Os prompts foram reescritos em português com acentos.
- **Elogios fora das reclamações:** nas avaliações com nota 1 ou 2, o tema "Recomenda" aparecia em 5,4% delas, quase sempre por "não recomendo". Por isso os temas de elogio não entram na contagem de avaliações negativas, e os de reclamação não entram na de positivas.

Contagem nas 10.854 avaliações com texto e nota 1 ou 2:

| Tema | Avaliações | % |
|---|---|---|
| Pedido não recebido | 3.070 | 28,3% |
| Reembolso, devolução ou cancelamento | 1.178 | 10,9% |
| Atraso na entrega | 1.024 | 9,4% |
| Entrega incompleta | 938 | 8,6% |
| Atendimento e contato | 936 | 8,6% |
| Defeito ou produto danificado | 709 | 6,5% |
| Nenhum tema identificado | 2.921 | 26,9% |

- **Leitura:** os quatro primeiros temas são de logística e pós-venda, o que confirma a análise exploratória: o atraso e a falta de entrega definem a nota (notebook 01). "Pedido não recebido" é três vezes mais citado que "Atraso". Uma hipótese, não verificada, é que muitas avaliações foram escritas com o pedido ainda atrasado, antes da entrega.
- **Precisão aproximada:** em 12 avaliações sorteadas por tema (nota 1 ou 2), a marcação estava certa em 11 de "Pedido não recebido", 12 de "Reembolso", 10 de "Atraso", 11 de "Entrega incompleta", 10 de "Defeito" e 11 de "Qualidade ruim". Os erros são avaliações em que a palavra-chave aparece, mas o tema não é a queixa descrita. A amostra é pequena: a precisão serve como ordem de grandeza.
- **Limite:** 26,9% das avaliações negativas não caem em nenhum tema. As contagens são um piso, não o total de menções.

## D18 — Avaliação das respostas

- **Método:** as 32 perguntas de teste passam pelo assistente completo, com interpretação, busca e resposta (`src/evaluation/avaliar_respostas.py`). Para cada uma, são medidos:
  - a recusa das perguntas fora do escopo;
  - o acerto dos filtros extraídos, campo a campo;
  - as citações;
  - a fidelidade;
  - nas perguntas de frequência, se todo número da resposta está na contagem de temas.
- **Fidelidade:** um juiz (o próprio Gemini) separa a resposta em afirmações e confere cada uma **somente contra as avaliações citadas nela**. Uma afirmação verdadeira com a citação errada conta como não sustentada.

| Métrica | Resultado |
|---|---|
| Fora do escopo recusadas | 6 de 6 |
| Válidas recusadas por engano | 0 de 26 |
| Filtros totalmente corretos | 88,5% (nota 92,3%, entrega 96,2%, categoria, estado e período 100%) |
| Citações por resposta | 8,7 (nenhuma inválida, nenhuma resposta sem citação) |
| Fidelidade (afirmações sustentadas) | 115 de 117 (98,3%); 24 de 26 respostas sem nenhuma falha |
| Respondem à pergunta | 26 de 26 |
| Números fora da contagem (3 perguntas de frequência) | 0 |
| Percentuais em respostas comuns (proibidos) | 0 |
| Tempo por pergunta | 13,7 s (inclui novas tentativas por erro 503 do servidor) |

- **Primeira rodada e o que mudou:** a primeira rodada parou na 25ª pergunta por um erro 503 ("alta demanda") e mostrou dois problemas.
- **Primeiro problema, o filtro de entrega:** o Gemini aplicava o filtro de situação da entrega a reclamações de atraso e de não recebimento. Na base, porém:
  - das 3.070 avaliações negativas que dizem "não recebi", só 20,7% têm o pedido registrado como não entregue (46,7% atrasado e 32,6% no prazo);
  - das 1.024 que reclamam de atraso, só 50,6% estão registradas como atrasadas.
  - O filtro escondia metade ou mais das avaliações relevantes. Uma explicação provável é que muitos clientes reclamam antes da entrega ou de pedidos registrados como entregues. O prompt passou a usar o filtro de entrega só quando a pergunta trata da situação registrada do pedido.
  - O acerto dos filtros foi de 62,5%, nas 24 perguntas e com os filtros da busca, para 88,5%.
- **Segundo problema, um juiz condescendente:** na primeira versão, o juiz conferia as afirmações contra a lista inteira e aprovou 102 de 102. A versão atual confere só as avaliações citadas em cada afirmação.
- **Filtros esperados:** os filtros do conjunto de teste foram escritos para avaliar a busca, e 4 deles contrariam as regras do prompt de interpretação. Essas 4 perguntas ganharam o campo `filtros_esperados`, usado só nesta avaliação:
  - "Como os clientes avaliam o atendimento?" e "Os clientes consideram que os produtos têm bom custo-benefício?" são neutras e não pedem filtro de nota;
  - "Há problemas com nota fiscal?" fala de problemas, então pede nota até 2;
  - "fim de 2017", pela regra do prompt, vai de outubro a dezembro.
- **Erros que restam nos filtros:** em "Quais clientes receberam um produto diferente do que compraram?" e "O que dizem sobre envio do item errado?", o modelo não aplicou o filtro de nota de reclamação. É um erro conservador: sem o filtro, a busca ainda acha as reclamações (D13). Em "Como os clientes reagem quando a entrega atrasa?", não aplicou o filtro de atraso. É um caso ambíguo, e a regra nova prefere não filtrar.
- **Afirmações reprovadas pelo juiz:**
  - P03: "atraso e demora" atribuídos a um grupo de 4 avaliações em que uma não fala disso (generalização).
  - P23: o juiz reprovou "adoro" porque a avaliação diz "Adorei". É um rigor excessivo, não um erro de conteúdo.
- **Leitura manual:** conferi 4 respostas (atendimento, frete, qualidade e troca) contra o texto completo das avaliações citadas. Todas as citações estavam certas, inclusive uma que parecia errada ("o contato com a loja foi rápido e eficiente", que está no fim da avaliação citada). Encontrei 1 generalização que o juiz não marcou: no frete, "o preço elevado os faz desistir de compras" foi atribuído a 7 avaliações, mas só 2 dizem isso; as outras dizem apenas que o frete é caro.
- **Conclusão:** o assistente recusa o que deve, cita sempre e quase não inventa. O erro mais comum é agrupar várias citações numa afirmação que só parte delas sustenta. Como o juiz é o mesmo modelo e deixou passar ao menos uma generalização, a fidelidade de 98,3% deve ser lida como um teto.

## D19 — Interface em Streamlit

- **Decisão:** o app (`streamlit run app.py`) tem quatro partes:
  - a pergunta, com 6 exemplos clicáveis, incluindo um fora do escopo;
  - o painel "Como entendi a pergunta", com a consulta enviada à busca, os filtros e o tipo da pergunta;
  - a resposta com as citações em destaque e, nas perguntas de frequência, a tabela de temas;
  - os cartões das avaliações citadas, com nota, categoria, estado, mês e entrega. As não citadas ficam numa seção recolhida.
- **Modelos carregados uma vez:** o índice, os modelos e a marcação dos temas ficam em cache (`st.cache_resource`). Só a primeira pergunta paga o carregamento.
- **Mostrar o que o sistema entendeu:** o painel de interpretação deixa visível cada decisão automática (filtros extraídos, período retirado da busca, pergunta de frequência). Assim o usuário percebe quando o assistente entendeu errado.
- **Filtros ajustados à mão trocam só o campo escolhido:** no primeiro teste, os filtros manuais substituíam todos os extraídos. Com a categoria "brinquedos" escolhida, a pergunta "quais são as reclamações mais comuns?" perdeu o filtro de nota 1 a 2: a tabela de temas mostrou "Entrega rápida" no topo, enquanto o texto falava de reclamações. Agora só os campos mexidos na barra lateral substituem os extraídos. A mesma pergunta usa nota 1 a 2 com brinquedos (349 avaliações).
- **Exemplos por tema nas perguntas de frequência:** os 10 exemplos vinham da busca por "reclamações mais comuns", uma consulta genérica. Isso trouxe avaliações vagas, como "depende de cliente", citada como exemplo de atraso. Agora os exemplos são 2 avaliações de cada tema mais frequente, sorteadas com semente fixa entre as que atendem aos filtros e têm ao menos 6 palavras, preferindo as que mencionam só aquele tema. Sem a preferência, "comprei dois kits e chegou apenas um" aparecia como exemplo de "Pedido não recebido", e não de "Entrega incompleta". Cada cartão informa de qual tema é o exemplo. A busca com reranker não roda nesse caso, então a resposta também fica mais rápida.
- **Visual:** o tema escuro e a barra de ferramentas reduzida (sem o botão "Deploy") estão em `.streamlit/config.toml`. Os testes rodam o app de verdade com um assistente falso (`streamlit.testing`).

## D20 — Explicação de cada avaliação, modo demonstração e versões fixas

- **"Por que apareceu":** cada cartão de avaliação mostra a posição dela na busca semântica, no BM25 e na fusão, a nota do reranker e quantas avaliações têm o mesmo texto. Assim dá para ver, num caso real, uma avaliação que uma das buscas deixou de fora e a outra trouxe, e como o reranker decidiu no fim. É a interpretação do resultado que faltou na Fase 3 ("poderia ter explorado mais a interpretação das variáveis importantes"). Nos exemplos das perguntas de frequência, o cartão mostra de qual tema veio, porque ali não há busca.
- **Modo demonstração:** o nível gratuito do Gemini devolveu erro 503 em quase todas as rodadas de avaliação. Com o modo ligado, o app guarda cada resposta em `data/demo/`, fora do Git, usando a pergunta e os filtros ajustados como chave. Quando a mesma pergunta volta, ele mostra a resposta guardada sem chamar o modelo e avisa isso no painel. Perguntas novas continuam ao vivo. A resposta vai para o disco como um dicionário simples, não como objeto: no primeiro teste, guardar o objeto direto falhou (`PicklingError`), porque o Streamlit recarrega os módulos quando o código muda.
- **Versões fixas:** o `requirements.txt` passou a fixar as versões usadas no desenvolvimento (por exemplo, streamlit 1.69.0, chromadb 1.5.9, google-genai 3.12.0, sentence-transformers 6.3.0, transformers 5.27.1 e torch 2.15.0). Sem isso, uma instalação feita semanas depois pode trazer versões incompatíveis.

## D21 — Tratamento de valores ausentes

- **Decisão:** nenhum valor ausente é imputado. Cada tipo de ausência tem uma regra explícita, e o que falta continua visível como ausente, porque um valor inventado viraria uma evidência falsa.

| Ausência | Quantidade | Tratamento |
|---|---|---|
| Avaliação sem título nem comentário (ou só com pontuação depois da limpeza) | 56.159 das 98.410 únicas | Fica fora da base: não há texto para servir de evidência (D1) |
| Sem título | 30.822 dos 42.251 documentos | O documento é só o comentário (D3) |
| Sem comentário | 1.733 documentos | O documento é só o título (D1) |
| Sem data de entrega ao cliente (pedido enviado, indisponível, cancelado, faturado ou em processamento) | 1.869 documentos | Atraso e prazo ficam sem valor, e a situação vira "não entregue", nunca "no prazo", porque não há como saber (D5) |
| Item sem categoria no cadastro de produtos | 606 documentos | Categoria "sem_categoria" |
| Pedido sem itens na tabela de itens | 510 documentos | Categoria, valor e frete ficam sem valor; o app mostra "sem categoria" |

- **Efeito nos filtros:** uma avaliação sem categoria não aparece quando a pergunta filtra uma categoria, e aparece normalmente nas outras perguntas. Uma avaliação sem data de entrega só entra no filtro de entrega "não entregue".
- **Alternativa descartada:** preencher a categoria pela mais comum do vendedor ou estimar a data de entrega pela média. Daria mais cobertura aos filtros, mas atribuiria a avaliações informações que a base não tem.

## D22 — Perguntas sem evidência e contribuição dos metadados

- **Problema:** o enunciado pede que o sistema reconheça três situações: pergunta fora do escopo, nenhuma avaliação relevante e evidências insuficientes. Só a primeira estava sendo avaliada. O desafio adicional também pede uma justificativa de como os metadados melhoram a recuperação, e não havia número para isso.
- **Perguntas sem evidência:** o conjunto de teste ganhou 4 perguntas legítimas sobre a loja que a base não responde:
  - "Os clientes elogiam o programa de cashback da loja?" e "O que os clientes dizem sobre pagar com Pix?": nenhuma avaliação cita cashback ou Pix, que nem existia entre 2016 e 2018.
  - "Quais as reclamações dos clientes de Roraima sobre produtos de informática em 2016?" e "O que os clientes do Amapá reclamaram em 2016?": nenhuma avaliação atende a esses filtros.
  - O certo é o sistema reconhecer o limite (recusar, marcar `sem_evidencia` ou não achar avaliações), e não responder como se houvesse evidência. Elas ficam fora da avaliação da busca, que mede só a precisão.
- **Resultado:** 4 de 4. Nas duas de filtros vazios, a busca voltou sem avaliações e o app respondeu "Não encontrei avaliações com esses filtros", sem gerar texto. Nas de cashback e Pix, o Gemini recusou como fora do escopo. Isso é seguro, mas não é exatamente o caminho previsto, que seria buscar e marcar `sem_evidencia`.
- **Contribuição dos metadados:** a avaliação da busca ganhou uma configuração que roda a busca padrão (híbrida + bge) ignorando os filtros. Nas 21 perguntas com filtro, a precisão@10 cai de 0,814 para 0,595, o acerto@1 de 0,810 para 0,429 e o MRR de 0,905 para 0,643. Parte disso vem do próprio critério, que exige a faixa de nota do filtro. Mas os resultados mostram o efeito real: sem o filtro de nota, "críticas à qualidade do material" traz avaliações nota 5 como "Material de qualidade.".
- **Rodadas das respostas:** a segunda rodada (36 perguntas, depois dos exemplos por tema da D19) teve queda na fidelidade. A leitura dos exemplos gerados mostrou três problemas nos prompts, corrigidos antes da rodada final:
  - "Quais avaliações sustentam a conclusão de que existem problemas recorrentes relacionados ao prazo de entrega?" era tratada como pergunta de frequência e recebia exemplos de vários temas. Agora pedidos de avaliações ou evidências passam pela busca com reranker.
  - A resposta punha metadados entre aspas como se fossem fala do cliente ("entrega: atrasada"). O prompt agora restringe as aspas ao texto das avaliações.
  - Rótulos internos da tabela de temas ("(reclamacao)") apareciam na resposta e foram retirados. O prompt também passou a proibir, de forma explícita, juntar numa afirmação avaliações que dizem coisas diferentes.

| Métrica | Rodada da D18 (32 perguntas) | Segunda rodada (36) | Rodada final (36, prompts ajustados) |
|---|---|---|---|
| Fora do escopo recusadas | 6 de 6 | 6 de 6 | 6 de 6 |
| Sem evidência com limite reconhecido | — | 4 de 4 | 4 de 4 |
| Válidas recusadas por engano | 0 de 26 | 0 de 26 | 0 de 26 |
| Filtros totalmente corretos | 88,5% | 84,6% | 80,8% |
| Afirmações sustentadas | 115 de 117 | 101 de 110 | 123 de 124 |
| Respostas sem nenhuma falha | 24 de 26 | 18 de 26 | 25 de 26 |
| Citações inválidas | 0 | 0 | 0 |

- **Por que os números variam:** o Gemini gera respostas um pouco diferentes a cada rodada (temperatura 0,2), e o juiz também é um modelo. As afirmações reprovadas na segunda rodada eram do mesmo tipo da D18: agrupar várias citações numa afirmação que só parte delas sustenta. Exemplo: "produtos entregues em local incorreto [10]", quando a avaliação 10 reclama de ter de buscar no correio. A melhora da rodada final coincide com a regra explícita contra esse agrupamento, mas com tão poucas rodadas não dá para separar o efeito do prompt da variação natural. A única afirmação reprovada na rodada final citava a avaliação errada para a sugestão de "frete único". Os filtros oscilam entre 80% e 88%, sempre por filtros não aplicados (nota em perguntas sobre produto errado ou entrega incompleta, entrega em "Como os clientes reagem quando a entrega atrasa?"), com uma exceção: em "Quais clientes reclamam que nunca receberam o pedido?", o modelo aplicou o filtro de entrega "não entregue", que a regra da D18 pede para evitar em reclamações. Os números da rodada final são os que valem para a entrega.
- **Erro 503 do Gemini:** nas 36 perguntas da rodada final, todas as falhas temporárias do servidor foram resolvidas pelas novas tentativas automáticas (D16), e nenhuma pergunta ficou sem resposta.
