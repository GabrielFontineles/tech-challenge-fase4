# Exemplos de perguntas e respostas

Respostas reais do assistente, geradas em 26/12/2026 por `python src/rag/gerar_exemplos.py`, sem edição manual. As perguntas são as do enunciado do Tech Challenge (exemplos de exploração e desafio de metadados), mais dois casos de limite. Cada citação [n] aponta para a avaliação de mesmo número na lista abaixo da resposta.

## Investigação de reclamações

**Pergunta:** Quais são os principais problemas relatados pelos clientes em suas avaliações?

**Como foi entendida:** busca "principais problemas relatados avaliações" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

O principal problema relatado é o pedido não recebido, presente em 3070 de 10854 (28,3%) avaliações, com clientes afirmando que "Ainda não recebi" [2]. Outro problema frequente é o atraso na entrega, citado em 1024 de 10854 (9,4%) avaliações, onde há queixas de que o "Produto não chegou" [1]. A entrega incompleta aparece em 938 de 10854 (8,6%) avaliações, exemplificada por casos em que o cliente relata que "Comprei dois produtos e recebi apenas um" [7]. Por fim, problemas de atendimento e contato ocorrem em 936 de 10854 (8,6%) avaliações, com relatos de que "simplesmente ignoraram" [10] os pedidos de esclarecimento.

A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito.

**Temas em 10.854 avaliações** (palavras-chave):

| Tema | Avaliações | % |
| --- | --- | --- |
| Pedido não recebido | 3070 | 28,3% |
| Reembolso, devolução ou cancelamento | 1178 | 10,9% |
| Atraso na entrega | 1024 | 9,4% |
| Entrega incompleta | 938 | 8,6% |
| Atendimento e contato | 936 | 8,6% |
| Defeito ou produto danificado | 709 | 6,5% |

**Avaliações citadas:**

- **[1]** nota 1 · perfumaria · PR · 2017-02 · entrega: Atrasada — "Produto não chegou e não tenho informações de postagem do produto" <br>`79a1f09a1fa57eed5af596c4fdbe5131` · exemplo do tema nao_recebido
- **[2]** nota 1 · moveis decoracao · RJ · 2017-03 · entrega: Não entregue — "Ainda não recebi. Já paguei! Absurdo! Falta de consideração pelo consumidor ... Procon" <br>`3b77d79b82627d331ac57dd219190025` · exemplo do tema nao_recebido
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Investigação de um tema específico

**Pergunta:** O que os clientes relatam sobre problemas relacionados à entrega?

**Como foi entendida:** busca "problemas relacionados à entrega" · filtros: nenhum · tipo: o que os clientes dizem

**Resposta:**

Os clientes relatam diversos problemas relacionados à entrega, sendo o atraso e a demora um dos pontos mais citados, com relatos de "Atraso na entrega" [3], "Tive atraso na entrega" [5], "Demora entrega" [9], "demora na entrega" [10], além de clientes que afirmam "estou tendo problemas com a entrega do produto é lamentável" [2]. Outros consumidores apontam que o produto não foi entregue, mencionando que "não recebi o produto ainda" [4], que "a mercadoria não foi entrgue" [7] e que "Ja é as egunda vez que tenho problemas com entregas" [8]. Há também reclamações sobre o envio incompleto, onde o cliente relata que "não mandaram todos os produtos!" [1], bem como menções a "Problemas com os Correios" [6].

**Avaliações citadas:**

- **[1]** nota 1 · informatica acessorios · SP · 2017-11 · entrega: No prazo — "Tive problemas com a entrega. E ainda não mandaram todos os produtos!" <br>`4589b661245306b0f4ce2ee972bbf1ab` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 14º · fusão: 28º · reranker: 0,89
- **[2]** nota 1 · automotivo · RS · 2018-06 · entrega: Atrasada — "estou tendo problemas com a entrega do produto é lamentável." <br>`daa6deed220cd3beeb7bfe4648a6a912` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 12º · fusão: 24º · reranker: 0,88
- **[3]** nota 2 · esporte lazer · RJ · 2018-03 · entrega: Atrasada — "Atraso na entrega" <br>`048f89d5550f6d495dbfb726b23ba2a1` · Por que apareceu: busca semântica: 4º · BM25: fora dos 100 primeiros · fusão: 10º · reranker: 0,87 · 10 avaliações com este texto
- **[4]** nota 2 · beleza saude · MG · 2018-03 · entrega: Não entregue — "Tive problemas com a entrega, não recebi o produto ainda." <br>`8dda0b425abc1dff16f4f1d295f80c3e` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 11º · fusão: 23º · reranker: 0,80
- **[5]** nota 3 · esporte lazer · RJ · 2017-12 · entrega: Atrasada — "Tive atraso na entrega" <br>`86cb30e96939f06396356768082e8c97` · Por que apareceu: busca semântica: 7º · BM25: fora dos 100 primeiros · fusão: 15º · reranker: 0,80
- **[6]** nota 5 · telefonia · RJ · 2017-03 · entrega: Não entregue — "Problemas com os Correios" <br>`76b6638337d73bf92e5936c1a69769c9` · Por que apareceu: busca semântica: 6º · BM25: 49º · fusão: 1º · reranker: 0,72
- **[7]** nota 2 · malas acessorios · PE · 2017-08 · entrega: Atrasada — "tive problemas com a entrega a mercadoria não foi entrgue" <br>`ebc75dc1e5f1aab722d127a0847be818` · Por que apareceu: busca semântica: 85º · BM25: 3º · fusão: 3º · reranker: 0,64
- **[8]** nota 1 · moveis quarto · MG · 2018-02 · entrega: Não entregue — "Ja é as egunda vez que tenho problemas com entregas" <br>`eef257db1ec8d36de355d272048eb3e7` · Por que apareceu: busca semântica: 9º · BM25: fora dos 100 primeiros · fusão: 19º · reranker: 0,63
- **[9]** nota 3 · pet shop · SP · 2017-11 · entrega: No prazo — "Demora entrega" <br>`f09b051abf307c8693ad220930fd39cd` · Por que apareceu: busca semântica: 15º · BM25: fora dos 100 primeiros · fusão: 30º · reranker: 0,60
- **[10]** nota 1 · beleza saude · PR · 2018-05 · entrega: Atrasada — "demora na entrega" <br>`0fc42b14539f4177f534382d69d82d3c` · Por que apareceu: busca semântica: 2º · BM25: fora dos 100 primeiros · fusão: 7º · reranker: 0,56 · 12 avaliações com este texto

## Busca por experiências positivas

**Pergunta:** Quais aspectos da experiência de compra são mais elogiados pelos clientes?

**Como foi entendida:** busca "aspectos da experiência de compra elogiados pelos clientes" · filtros: nota 4-5 · tipo: frequência (contagem de temas)

**Resposta:**

O aspecto mais frequente é a entrega rápida, presente em 6547 de 27791 avaliações (23,6%), com clientes destacando que o pedido "chegou antes do prazo" [1, 2] e foi entregue "no prazo" [3, 4, 5, 9]. Outro ponto muito elogiado é a recomendação da loja ou do produto, que aparece em 5695 de 27791 avaliações (20,5%), com comentários como "Recomendo d+ os dois!" [3] e "Eu recomendo" [4]. A boa qualidade também é muito elogiada, aparecendo em 2434 de 27791 avaliações (8,8%), com menções de que o "Produto é de qualidade" [3, 5] e "Produto de boa qualidade" [6]. A embalagem foi elogiada em 1006 de 27791 avaliações (3,6%), destacando que o produto foi enviado "bem embalado e protegido" [8]. O preço e custo-benefício foram citados em 877 de 27791 avaliações (3,2%), com elogios a um "preço bom" [9] e "preço bastante atrativo" [10].

A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito.

**Temas em 27.791 avaliações** (palavras-chave):

| Tema | Avaliações | % |
| --- | --- | --- |
| Entrega rápida | 6547 | 23,6% |
| Recomenda a loja ou o produto | 5695 | 20,5% |
| Boa qualidade | 2434 | 8,8% |
| Embalagem | 1006 | 3,6% |
| Preço e custo-benefício | 877 | 3,2% |
| Atendimento e contato | 745 | 2,7% |

**Avaliações citadas:**

- **[1]** nota 5 · eletronicos · AL · 2018-01 · entrega: No prazo — "Contente com produto. Chegou antes do prazo, isso me deixou muito feliz. Produto é que é ofertado." <br>`98ca992458b96baa4eda145bec736be1` · exemplo do tema rapidez
- **[2]** nota 5 · automotivo · SP · 2017-09 · entrega: No prazo — "ótima compra, chegou antes do prazo" <br>`ecd98dc8ba2827efbbbfd45e887948b2` · exemplo do tema rapidez
- **[3]** nota 5 · informatica acessorios · RN · 2018-01 · entrega: No prazo — "Minha experiência com essa loja tem sido satisfatória. O produto é de qualidade, e entrega no prazo. Recomendo d+ os dois!" <br>`9f0dadfb538e4553d0c9753563b7f88c` · exemplo do tema recomendacao
- **[4]** nota 4 · relogios presentes · RJ · 2017-02 · entrega: No prazo — "Produto correto e entregue no prazo conforme acordado. Eu recomendo." <br>`31f71d900826f7392e11368d8d3455fe` · exemplo do tema recomendacao
- **[5]** nota 5 · pet shop · PA · 2017-03 · entrega: No prazo — "Produto de qualidade e entrega no prazo correto." <br>`889e44c85b90f4a00b3eccecf3ae794d` · exemplo do tema qualidade_boa
- **[6]** nota 5 · esporte lazer · SC · 2018-05 · entrega: No prazo — "Tudo otimo. Produto de boa qualidade" <br>`357ae788616bca8947400ec7a28f0b9c` · exemplo do tema qualidade_boa
- **[8]** nota 5 · livros tecnicos · BA · 2018-08 · entrega: No prazo — "Conforme o esperado! Só tenho agradecer pela seriedade da loja, de ter enviado logo o produto, bem embalado e protegido. Grato." <br>`cbffd84f7a73a63423400ba8ce7349b6` · exemplo do tema embalagem
- **[9]** nota 5 · ferramentas jardim · PI · 2018-02 · entrega: No prazo — "Produto bom, preço bom, entregue no prazo." <br>`7ed38cefaa344552da8c063872e18974` · exemplo do tema preco
- **[10]** nota 4 · ferramentas jardim · MG · 2017-11 · entrega: No prazo — "Ótimo produto de Fácil manuseio. E preço bastante atrativo." <br>`c479e65d0252aefb7c63fc4db221696c` · exemplo do tema preco

## Investigação de insatisfação

**Pergunta:** Quais padrões podem ser identificados nas avaliações de clientes insatisfeitos?

**Como foi entendida:** busca "Quais padrões podem ser identificados nas avaliações de clientes insatisfeitos?" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

O tema mais frequente é pedido não recebido, presente em 3070 de 10854 (28,3%) avaliações, com clientes afirmando que o "Produto não chegou" [1] ou que "Ainda não recebi. Já paguei!" [2]. Outro padrão importante envolve reembolso, devolução ou cancelamento, presente em 1178 de 10854 (10,9%) avaliações, relatado quando o item "não foi como eu esperava quero devolver o produto" [4]. O atraso na entrega aparece em 1024 de 10854 (9,4%) avaliações, com menções de que "demorou demais a entrega" [5]. A entrega incompleta surge em 938 de 10854 (8,6%) avaliações, exemplificada por quem diz que "Comprei dois produtos e recebi apenas um" [7]. Por fim, problemas de atendimento e contato ocorrem em 936 de 10854 (8,6%) avaliações, com queixas de "Pessimo atendimento, sem canal de reclamação" [9].

A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito.

**Temas em 10.854 avaliações** (palavras-chave):

| Tema | Avaliações | % |
| --- | --- | --- |
| Pedido não recebido | 3070 | 28,3% |
| Reembolso, devolução ou cancelamento | 1178 | 10,9% |
| Atraso na entrega | 1024 | 9,4% |
| Entrega incompleta | 938 | 8,6% |
| Atendimento e contato | 936 | 8,6% |
| Defeito ou produto danificado | 709 | 6,5% |

**Avaliações citadas:**

- **[1]** nota 1 · perfumaria · PR · 2017-02 · entrega: Atrasada — "Produto não chegou e não tenho informações de postagem do produto" <br>`79a1f09a1fa57eed5af596c4fdbe5131` · exemplo do tema nao_recebido
- **[2]** nota 1 · moveis decoracao · RJ · 2017-03 · entrega: Não entregue — "Ainda não recebi. Já paguei! Absurdo! Falta de consideração pelo consumidor ... Procon" <br>`3b77d79b82627d331ac57dd219190025` · exemplo do tema nao_recebido
- **[4]** nota 2 · relogios presentes · PE · 2018-02 · entrega: No prazo — "não foi como eu esperava quero devolver o produto" <br>`61330a64c0f3647fef85341f2a497f42` · exemplo do tema reembolso
- **[5]** nota 2 · moveis sala · RJ · 2018-03 · entrega: No prazo — "demorou demais a entrega. produto nao muito reforçado mas bonito" <br>`f45a6fc6537406572a422d87a295b6f6` · exemplo do tema atraso
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[9]** nota 1 · construcao ferramentas construcao · RJ · 2018-01 · entrega: Atrasada — "Pessimo atendimento, sem canal de reclamação fornecedor" <br>`10b73c782535c2ca6f5df1188f3785a6` · exemplo do tema atendimento

## Exploração baseada em evidências

**Pergunta:** Quais avaliações sustentam a conclusão de que existem problemas recorrentes relacionados ao prazo de entrega?

**Como foi entendida:** busca "avaliações sobre problemas relacionados ao prazo de entrega" · filtros: nenhum · tipo: o que os clientes dizem

**Resposta:**

Vários clientes mencionam a demora na entrega, com reclamações sobre "Um prazo de entrega demorado" [1], "Prazo de entrega" [2], "Demora na entrega do produto" [4], "demora na entrega" [6], "demora com a entrega" [7] e o fato de que o produto "Não atendeu ao prazo limite de entrega" [9]. Além disso, há um relato específico informando que o pedido foi "Entregue fora do prazo" [3].

**Avaliações citadas:**

- **[1]** nota 3 · artes · RJ · 2017-08 · entrega: No prazo — "Um prazo de entrega demorado" <br>`cc7aa30132ae7195c15ac60a6d96f63d` · Por que apareceu: busca semântica: 6º · BM25: fora dos 100 primeiros · fusão: 12º · reranker: 0,59
- **[2]** nota 1 · cama mesa banho · RJ · 2018-05 · entrega: No prazo — "Prazo de entrega" <br>`e8a7de56575f45bfff67b585209c037f` · Por que apareceu: busca semântica: 4º · BM25: fora dos 100 primeiros · fusão: 8º · reranker: 0,39
- **[3]** nota 4 · esporte lazer · SP · 2018-02 · entrega: No prazo — "Entregue fora do prazo - problemas no correio..." <br>`faf8f6ddccfdb84e6b411dea8c1c339e` · Por que apareceu: busca semântica: 3º · BM25: 41º · fusão: 1º · reranker: 0,35
- **[4]** nota 1 · eletroportateis · SP · 2017-11 · entrega: Não entregue — "Demora na entrega do produto" <br>`a0c63682a960eb52adde9feaf9c9b3b7` · Por que apareceu: busca semântica: 12º · BM25: fora dos 100 primeiros · fusão: 24º · reranker: 0,23 · 2 avaliações com este texto
- **[6]** nota 1 · beleza saude · PR · 2018-05 · entrega: Atrasada — "demora na entrega" <br>`0fc42b14539f4177f534382d69d82d3c` · Por que apareceu: busca semântica: 11º · BM25: fora dos 100 primeiros · fusão: 21º · reranker: 0,16 · 12 avaliações com este texto
- **[7]** nota 2 · perfumaria · SC · 2018-01 · entrega: Atrasada — "demora com a entrega" <br>`35d70a9ae74fa7c6bc01125f3ef0f04b` · Por que apareceu: busca semântica: 8º · BM25: fora dos 100 primeiros · fusão: 16º · reranker: 0,13
- **[9]** nota 1 · ferramentas jardim · SP · 2017-01 · entrega: Não entregue — "Não atendeu ao prazo limite de entrega." <br>`7cc3d78254a965b81c30140b85649d66` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 4º · fusão: 7º · reranker: 0,08

## Metadados: nota

**Pergunta:** Quais são os principais problemas relatados nas avaliações com nota baixa?

**Como foi entendida:** busca "principais problemas relatados" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

O principal problema relatado é o pedido não recebido, presente em 3070 de 10854 (28,3%) avaliações, com clientes afirmando "Produto não chegou" [1] e "Ainda não recebi. Já paguei!" [2]. O tema de reembolso, devolução ou cancelamento aparece em 1178 de 10854 (10,9%) avaliações, incluindo relatos onde "não foi como eu esperava quero devolver o produto" [4]. O atraso na entrega é mencionado em 1024 de 10854 (9,4%) avaliações, com reclamações de que "demorou demais a entrega" [5]. A entrega incompleta surge em 938 de 10854 (8,6%) avaliações, exemplificada por "Comprei dois produtos e recebi apenas um" [7] e "Entrega incompleta. Comprei 2 tapetes e so recebi um" [8]. Problemas de atendimento e contato ocorrem em 936 de 10854 (8,6%) avaliações, destacados por "Pessimo atendimento, sem canal de reclamação fornecedor" [9] e clientes que dizem "simplesmente ignoraram" [10].

A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito.

**Temas em 10.854 avaliações** (palavras-chave):

| Tema | Avaliações | % |
| --- | --- | --- |
| Pedido não recebido | 3070 | 28,3% |
| Reembolso, devolução ou cancelamento | 1178 | 10,9% |
| Atraso na entrega | 1024 | 9,4% |
| Entrega incompleta | 938 | 8,6% |
| Atendimento e contato | 936 | 8,6% |
| Defeito ou produto danificado | 709 | 6,5% |

**Avaliações citadas:**

- **[1]** nota 1 · perfumaria · PR · 2017-02 · entrega: Atrasada — "Produto não chegou e não tenho informações de postagem do produto" <br>`79a1f09a1fa57eed5af596c4fdbe5131` · exemplo do tema nao_recebido
- **[2]** nota 1 · moveis decoracao · RJ · 2017-03 · entrega: Não entregue — "Ainda não recebi. Já paguei! Absurdo! Falta de consideração pelo consumidor ... Procon" <br>`3b77d79b82627d331ac57dd219190025` · exemplo do tema nao_recebido
- **[4]** nota 2 · relogios presentes · PE · 2018-02 · entrega: No prazo — "não foi como eu esperava quero devolver o produto" <br>`61330a64c0f3647fef85341f2a497f42` · exemplo do tema reembolso
- **[5]** nota 2 · moveis sala · RJ · 2018-03 · entrega: No prazo — "demorou demais a entrega. produto nao muito reforçado mas bonito" <br>`f45a6fc6537406572a422d87a295b6f6` · exemplo do tema atraso
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[8]** nota 1 · cama mesa banho · RJ · 2018-04 · entrega: No prazo — "Entrega incompleta. Comprei 2 tapetes e so recebi um. Já reclamei e não tive resposta." <br>`1efffbf71e534f06957776cd3104b57b` · exemplo do tema entrega_parcial
- **[9]** nota 1 · construcao ferramentas construcao · RJ · 2018-01 · entrega: Atrasada — "Pessimo atendimento, sem canal de reclamação fornecedor" <br>`10b73c782535c2ca6f5df1188f3785a6` · exemplo do tema atendimento
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Metadados: categoria

**Pergunta:** O que os clientes mais elogiam em produtos de beleza e saúde?

**Como foi entendida:** busca "O que os clientes elogiam em produtos de beleza e saúde?" · filtros: nota 4-5; categoria: beleza_saude · tipo: frequência (contagem de temas)

**Resposta:**

O tema mais frequente é a entrega rápida, presente em 652 de 2440 (26,7%) avaliações, com elogios de que foi "entregue corretamente antes do prazo estipulado" [1] e "entregue rápido" [2]. Em seguida, a recomendação da loja ou do produto aparece em 525 de 2440 (21,5%) avaliações, com clientes afirmando que "Recomendo para todos" [3] e que é uma "Ótima loja virtual" [3]. A boa qualidade é mencionada em 157 de 2440 (6,4%) avaliações, destacando que é um "Produto de boa qualidade" [5]. A embalagem é citada em 85 de 2440 (3,5%) avaliações, com menções de que o produto veio "bem embalado" [7]. Por fim, o preço e custo-benefício aparecem em 62 de 2440 (2,5%) avaliações, com clientes dizendo que "o preço é justo" [10].

A contagem usa palavras-chave e considera só quem escreveu avaliação; quem escreve tende a ser o cliente mais insatisfeito.

**Temas em 2.440 avaliações** (palavras-chave):

| Tema | Avaliações | % |
| --- | --- | --- |
| Entrega rápida | 652 | 26,7% |
| Recomenda a loja ou o produto | 525 | 21,5% |
| Boa qualidade | 157 | 6,4% |
| Embalagem | 85 | 3,5% |
| Preço e custo-benefício | 62 | 2,5% |
| Atendimento e contato | 61 | 2,5% |

**Avaliações citadas:**

- **[1]** nota 5 · beleza saude · SP · 2017-05 · entrega: No prazo — "Parabéns, excelente serviço, entregue corretamente antes do prazo estipulado. Fiquei satisfeito" <br>`c4b0d6cf3a7b184642148c19d51c560f` · exemplo do tema rapidez
- **[2]** nota 4 · beleza saude · DF · 2017-07 · entrega: No prazo — "foi entregue rápido e é um bom produto" <br>`f9622da79ffde3f036f6845c36c2945a` · exemplo do tema rapidez
- **[3]** nota 5 · beleza saude · SP · 2018-04 · entrega: No prazo — "Recomendo para todos que eu conheço !! Ótima loja virtual !! Vocês estão de parabéns!!" <br>`29f0553ef5b2a26bfe73dad354ca6e09` · exemplo do tema recomendacao
- **[5]** nota 5 · beleza saude · SP · 2018-04 · entrega: No prazo — "Muito bom. Produto de boa qualidade, ótima costura, superou minhas expectativas." <br>`650b166de480d4c326751c1efa14a232` · exemplo do tema qualidade_boa
- **[7]** nota 4 · beleza saude · SP · 2017-05 · entrega: No prazo — "Produto bem embalado e entrega de qualidade" <br>`804105bc209a47162a1dbf0911b3240a` · exemplo do tema embalagem
- **[10]** nota 4 · beleza saude · RS · 2018-01 · entrega: No prazo — "Gostei de comprar nessa loja o preço é justo" <br>`15dfb8212de157e56af783679f642a3d` · exemplo do tema preco

## Limite: sem evidência na base

**Pergunta:** Os clientes elogiam o programa de cashback da loja?

**Como foi entendida:** busca "Os clientes elogiam o programa de cashback da loja?" · filtros: nota 4-5 · tipo: o que os clientes dizem

> Aviso do sistema: as avaliações encontradas não respondem bem à pergunta.

**Resposta:**

As avaliações fornecidas não mencionam o programa de cashback da loja, focando apenas em elogios gerais ao atendimento, recomendação da loja e prazos de entrega [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].

**Avaliações citadas:**

- **[1]** nota 4 · papelaria · SP · 2018-01 · entrega: No prazo — "A loja está de parabéns." <br>`a26c736dd1f0776fbcbb616f8b637ff5` · Por que apareceu: busca semântica: 3º · BM25: fora dos 100 primeiros · fusão: 11º · reranker: 0,35
- **[2]** nota 5 · construcao ferramentas jardim · MG · 2018-05 · entrega: No prazo — "Parabéns pelo compromisso com os clientes" <br>`f6853e4f1d0f639a934b661f2787aa6f` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 5º · fusão: 15º · reranker: 0,02
- **[3]** nota 5 · brinquedos · RJ · 2017-06 · entrega: No prazo — "A loja sempre de parabéns." <br>`81b13982511ec0c56fc02924c8dbaace` · Por que apareceu: busca semântica: 8º · BM25: fora dos 100 primeiros · fusão: 20º · reranker: 0,02
- **[4]** nota 5 · beleza saude · MG · 2018-02 · entrega: No prazo — "Recomento a loja" <br>`d825cdaaa5648426b83fc2a19b6ef11f` · Por que apareceu: busca semântica: 6º · BM25: fora dos 100 primeiros · fusão: 17º · reranker: 0,01
- **[5]** nota 5 · brinquedos · AC · 2017-07 · entrega: No prazo — "Recomendo sim, a loja está de parabéns produto maravilhoso. Estou satisfeitíssima !!!" <br>`5cae393bbeb1a5c5d9be5528b5b38bba` · Por que apareceu: busca semântica: 9º · BM25: fora dos 100 primeiros · fusão: 22º · reranker: 0,01
- **[6]** nota 5 · telefonia · BA · 2017-04 · entrega: No prazo — "Recomendo a compra feita nessa loja por ter total respeito e responsabilidade para com os seus clientes." <br>`1229670ed2e33c9cf1da34cc8a14ecd6` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 8º · fusão: 19º · reranker: 0,01
- **[7]** nota 5 · relogios presentes · PE · 2018-07 · entrega: No prazo — "Super recomendo a loja parabéns." <br>`e69b84e386ca216892d55d2e001cf142` · Por que apareceu: busca semântica: 13º · BM25: fora dos 100 primeiros · fusão: 30º · reranker: 0,01
- **[8]** nota 5 · moveis escritorio · RJ · 2018-07 · entrega: No prazo — "Elogio. Entrega bem antes do prazo. Produto de excelente qualidade. Recomendo o produto e a loja." <br>`07a4c0fd1d3bc16284492825bdd62bff` · Por que apareceu: busca semântica: 1º · BM25: fora dos 100 primeiros · fusão: 7º · reranker: 0,01
- **[9]** nota 5 · beleza saude · RS · 2018-02 · entrega: No prazo — "Satisfeita com o produto e seqüência da transação. Recomendo a loja." <br>`8cf601488366f836b647c8a1d90ccca1` · Por que apareceu: busca semântica: 66º · BM25: 100º · fusão: 25º · reranker: 0,01
- **[10]** nota 5 · automotivo · RJ · 2018-05 · entrega: No prazo — "Super recomendo. Loja atenciosa com os clientes super recomendo; alem de toda atençao com os clientes produto chegou antes do prazo" <br>`38a982cbe0fc0d4815c0ec8f582ad35c` · Por que apareceu: busca semântica: 81º · BM25: 1º · fusão: 3º · reranker: 0,01

## Limite: fora do escopo

**Pergunta:** Qual é a capital da França?

**Resposta:** Só consigo responder perguntas sobre o que os clientes escreveram nas avaliações da loja (produtos, entrega, atendimento, preços...).

*Motivo da recusa (Gemini):* A pergunta trata de um conhecimento geral e não da experiência dos clientes da loja.
