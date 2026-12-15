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
