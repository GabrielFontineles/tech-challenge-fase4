# Exemplos de perguntas e respostas

Respostas reais do assistente, geradas em 26/12/2026 por `python src/rag/gerar_exemplos.py`, sem edição manual. As perguntas são as do enunciado do Tech Challenge (exemplos de exploração e desafio de metadados), mais dois casos de limite. Cada citação [n] aponta para a avaliação de mesmo número na lista abaixo da resposta.

## Investigação de reclamações

**Pergunta:** Quais são os principais problemas relatados pelos clientes em suas avaliações?

**Como foi entendida:** busca "principais problemas relatados pelos clientes" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

Os principais problemas relatados envolvem falhas na logística e no atendimento. O tema mais frequente é Pedido não recebido (reclamacao), presente em 3070 de 10854 (28,3%) avaliações, com clientes afirmando que não receberam a compra ou que o produto não chegou [1, 2]. Em seguida, destacam-se Reembolso, devolução ou cancelamento (reclamacao) com 1178 de 10854 (10,9%), Atraso na entrega (reclamacao) com 1024 de 10854 (9,4%) relatado por demora e falta de informações [1, 5, 6], Entrega incompleta (reclamacao) com 938 de 10854 (8,6%) onde clientes receberam apenas parte dos itens [7, 8], e Atendimento e contato (assunto) com 936 de 10854 (8,6%) devido a péssimo atendimento e ignorarem solicitações [9, 10].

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
- **[5]** nota 2 · moveis sala · RJ · 2018-03 · entrega: No prazo — "demorou demais a entrega. produto nao muito reforçado mas bonito" <br>`f45a6fc6537406572a422d87a295b6f6` · exemplo do tema atraso
- **[6]** nota 2 · sem categoria · SP · 2018-01 · entrega: Não entregue — "DEMOROU DEMAIS PRA INFORMAR QUE NÃO TINHA O PRODUTO EM ESTOQUE." <br>`76be8253fb9258cdd4c1210a6dfe9503` · exemplo do tema atraso
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[8]** nota 1 · cama mesa banho · RJ · 2018-04 · entrega: No prazo — "Entrega incompleta. Comprei 2 tapetes e so recebi um. Já reclamei e não tive resposta." <br>`1efffbf71e534f06957776cd3104b57b` · exemplo do tema entrega_parcial
- **[9]** nota 1 · construcao ferramentas construcao · RJ · 2018-01 · entrega: Atrasada — "Pessimo atendimento, sem canal de reclamação fornecedor" <br>`10b73c782535c2ca6f5df1188f3785a6` · exemplo do tema atendimento
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Investigação de um tema específico

**Pergunta:** O que os clientes relatam sobre problemas relacionados à entrega?

**Como foi entendida:** busca "O que os clientes relatam sobre problemas relacionados à entrega?" · filtros: nota 1-2 · tipo: o que os clientes dizem

**Resposta:**

Os clientes relatam diversos problemas relacionados à entrega, sendo o não recebimento dos produtos um dos principais motivos de reclamação [3, 4, 7, 8]. Há relatos de que o status consta como entregue, mas apenas parte dos itens foi recebida [1, 2]. Os consumidores também mencionam falta de contato, de posicionamento e de esclarecimentos por parte da empresa após ocorrências na entrega [7, 9]. Além disso, são apontados desencontros gerais nas entregas [10], transtornos devido a erros no produto enviado [5] e reincidência nos problemas de envio [6].

**Avaliações citadas:**

- **[1]** nota 1 · cool stuff · SP · 2018-06 · entrega: No prazo — "Em partes. Sou cliente há anos, porém sempre há divergências e problemas na entrega, consta como produto entregue, porém foi entregue apenas 1 produto, aguardo solução!" <br>`42a3a3e2b79465364e24f6f4c642bc23` · Por que apareceu: busca semântica: 1º · BM25: fora dos 100 primeiros · fusão: 13º · reranker: 0,32
- **[2]** nota 1 · informatica acessorios · SP · 2017-11 · entrega: No prazo — "Tive problemas com a entrega. E ainda não mandaram todos os produtos!" <br>`4589b661245306b0f4ce2ee972bbf1ab` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 3º · fusão: 18º · reranker: 0,12
- **[3]** nota 2 · beleza saude · MG · 2018-03 · entrega: Não entregue — "Tive problemas com a entrega, não recebi o produto ainda." <br>`8dda0b425abc1dff16f4f1d295f80c3e` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 11º · fusão: 30º · reranker: 0,10
- **[4]** nota 2 · sem categoria · SP · 2018-05 · entrega: Não entregue — "Problemas com entrega. Não chegou ainda estou na esperando ainda" <br>`20787e5ce2d5175a20135e52e3a701e8` · Por que apareceu: busca semântica: 28º · BM25: 66º · fusão: 10º · reranker: 0,08
- **[5]** nota 1 · telefonia · BA · 2018-01 · entrega: Atrasada — "O produto veio errado. o que é um transtorno visto que tive vários problemas com a entrega." <br>`0c4648b0b619f877a57bc44ff0121f1c` · Por que apareceu: busca semântica: fora dos 100 primeiros · BM25: 7º · fusão: 24º · reranker: 0,07
- **[6]** nota 1 · moveis quarto · MG · 2018-02 · entrega: Não entregue — "Ja é as egunda vez que tenho problemas com entregas" <br>`eef257db1ec8d36de355d272048eb3e7` · Por que apareceu: busca semântica: 16º · BM25: 65º · fusão: 6º · reranker: 0,06
- **[7]** nota 1 · cool stuff · SP · 2017-05 · entrega: Atrasada — "Me informaram que ocorreu um problema na entrega, e até agora não entraram em contato comigo para esclarecer o que houve. Até agora não recebi o produto." <br>`2bf5cb7bc41acf9177350b5eb46a563b` · Por que apareceu: busca semântica: 10º · BM25: fora dos 100 primeiros · fusão: 28º · reranker: 0,04
- **[8]** nota 1 · esporte lazer · SP · 2018-06 · entrega: Não entregue — "Produto não entregue. O produto ainda não foi entregue. Recebi a mensagem de que houve dificuldade na entrega" <br>`2f59a88f994c5d6f802f0ddab0dd785b` · Por que apareceu: busca semântica: 7º · BM25: fora dos 100 primeiros · fusão: 25º · reranker: 0,03
- **[9]** nota 1 · audio · AL · 2017-03 · entrega: Atrasada — "Até esta data não recebi um posicionamento sobre a entrega do produto comprado. Apenas enviaram um email dizendo que houve problema na entrega e até agora nada" <br>`b2253bbad8b5eac2bdc94b8bfa401938` · Por que apareceu: busca semântica: 8º · BM25: 80º · fusão: 4º · reranker: 0,03
- **[10]** nota 1 · cama mesa banho · SP · 2017-05 · entrega: No prazo — "muitos desencontros nas entregas de produtos" <br>`949eca021ed60d00a2d2bda3cc686d4d` · Por que apareceu: busca semântica: 9º · BM25: fora dos 100 primeiros · fusão: 27º · reranker: 0,02

## Busca por experiências positivas

**Pergunta:** Quais aspectos da experiência de compra são mais elogiados pelos clientes?

**Como foi entendida:** busca "Quais aspectos da experiência de compra são mais elogiados pelos clientes" · filtros: nota 4-5 · tipo: frequência (contagem de temas)

**Resposta:**

Os aspectos mais elogiados pelos clientes refletem-se nos temas da experiência de compra. O tema de entrega rápida (elogio) aparece em 6547 de 27791 avaliações (23,6%), com clientes satisfeitos afirmando que o pedido chegou "antes do prazo" [1, 2] e "no prazo" [3, 4, 5, 9]. O tema de recomendar a loja ou o produto (elogio) surge em 5695 de 27791 avaliações (20,5%), destacados por consumidores que dizem "Recomendo d+" [3] e "Eu recomendo" [4]. Por fim, o tema de boa qualidade (elogio) é mencionado em 2434 de 27791 avaliações (8,8%), elogiando que o "produto é de qualidade" [3, 5] e de "boa qualidade" [6].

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
- **[9]** nota 5 · ferramentas jardim · PI · 2018-02 · entrega: No prazo — "Produto bom, preço bom, entregue no prazo." <br>`7ed38cefaa344552da8c063872e18974` · exemplo do tema preco

## Investigação de insatisfação

**Pergunta:** Quais padrões podem ser identificados nas avaliações de clientes insatisfeitos?

**Como foi entendida:** busca "Quais os motivos de insatisfação e problemas relatados nas avaliações" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

Os principais padrões identificados nas avaliações de clientes insatisfeitos abrangem falhas na entrega, problemas com pedidos e dificuldades no atendimento. O tema mais frequente é o pedido não recebido, presente em 3070 de 10854 (28,3%) avaliações, com relatos de que o produto não chegou e falta de consideração [1, 2]. Em seguida, questões sobre reembolso, devolução ou cancelamento aparecem em 1178 de 10854 (10,9%) casos, como compras canceladas pelo site [3] e o desejo de devolução [4]. O atraso na entrega é citado em 1024 de 10854 (9,4%) avaliações, incluindo demoras na informação de estoque e problemas no transporte [1, 6, 10]. A entrega incompleta é mencionada em 938 de 10854 (8,6%) avaliações, como o recebimento de apenas um item dos comprados [7, 8]. Por fim, problemas de atendimento e contato ocorrem em 936 de 10854 (8,6%) avaliações, caracterizados por reclamações ignoradas e falta de canais de suporte [8, 9, 10].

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
- **[3]** nota 1 · papelaria · RJ · 2017-05 · entrega: Não entregue — "Recebi o produto de uma compra que foi cancelada pelo site no dia 07/05, e estou muito chateada com isso." <br>`60b24f8ff7973a143b7a780ef137d9d2` · exemplo do tema reembolso
- **[4]** nota 2 · relogios presentes · PE · 2018-02 · entrega: No prazo — "não foi como eu esperava quero devolver o produto" <br>`61330a64c0f3647fef85341f2a497f42` · exemplo do tema reembolso
- **[6]** nota 2 · sem categoria · SP · 2018-01 · entrega: Não entregue — "DEMOROU DEMAIS PRA INFORMAR QUE NÃO TINHA O PRODUTO EM ESTOQUE." <br>`76be8253fb9258cdd4c1210a6dfe9503` · exemplo do tema atraso
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[8]** nota 1 · cama mesa banho · RJ · 2018-04 · entrega: No prazo — "Entrega incompleta. Comprei 2 tapetes e so recebi um. Já reclamei e não tive resposta." <br>`1efffbf71e534f06957776cd3104b57b` · exemplo do tema entrega_parcial
- **[9]** nota 1 · construcao ferramentas construcao · RJ · 2018-01 · entrega: Atrasada — "Pessimo atendimento, sem canal de reclamação fornecedor" <br>`10b73c782535c2ca6f5df1188f3785a6` · exemplo do tema atendimento
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Exploração baseada em evidências

**Pergunta:** Quais avaliações sustentam a conclusão de que existem problemas recorrentes relacionados ao prazo de entrega?

**Como foi entendida:** busca "problemas relacionados ao prazo de entrega" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

O tema mais frequente relacionado à entrega é o pedido não recebido, presente em 3070 de 10854 (28,3%) avaliações, exemplificado por reclamações onde o "produto não chegou" [1] e "ainda não recebi" [2]. O tema de atraso na entrega aparece em 1024 de 10854 (9,4%) avaliações, com relatos de que a "entrega: atrasada" [1] e que houve "problema no transporte" [10], além de clientes apontando que "demorou demais a entrega" [5].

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
- **[5]** nota 2 · moveis sala · RJ · 2018-03 · entrega: No prazo — "demorou demais a entrega. produto nao muito reforçado mas bonito" <br>`f45a6fc6537406572a422d87a295b6f6` · exemplo do tema atraso
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Metadados: nota

**Pergunta:** Quais são os principais problemas relatados nas avaliações com nota baixa?

**Como foi entendida:** busca "principais problemas relatados nas avaliações" · filtros: nota 1-2 · tipo: frequência (contagem de temas)

**Resposta:**

Os principais problemas relatados nas avaliações incluem o pedido não recebido, presente em 3070 de 10854 (28,3%) dos casos, com clientes reclamando que a encomenda não chegou e citando falta de consideração [1, 2]. O tema de reembolso, devolução ou cancelamento aparece em 1178 de 10854 (10,9%) avaliações, com relatos de insatisfação sobre cancelamentos [3] e o desejo de devolver o produto [4]. O atraso na entrega é mencionado por 1024 de 10854 (9,4%) avaliações, com menções de demora e falta de informações [1, 6]. A entrega incompleta surge em 938 de 10854 (8,6%) avaliações, onde clientes afirmam que receberam apenas parte da compra [7, 8]. Por fim, problemas de atendimento e contato aparecem em 936 de 10854 (8,6%) avaliações, destacando péssimo atendimento e mensagens ignoradas [9, 10].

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
- **[3]** nota 1 · papelaria · RJ · 2017-05 · entrega: Não entregue — "Recebi o produto de uma compra que foi cancelada pelo site no dia 07/05, e estou muito chateada com isso." <br>`60b24f8ff7973a143b7a780ef137d9d2` · exemplo do tema reembolso
- **[4]** nota 2 · relogios presentes · PE · 2018-02 · entrega: No prazo — "não foi como eu esperava quero devolver o produto" <br>`61330a64c0f3647fef85341f2a497f42` · exemplo do tema reembolso
- **[6]** nota 2 · sem categoria · SP · 2018-01 · entrega: Não entregue — "DEMOROU DEMAIS PRA INFORMAR QUE NÃO TINHA O PRODUTO EM ESTOQUE." <br>`76be8253fb9258cdd4c1210a6dfe9503` · exemplo do tema atraso
- **[7]** nota 2 · sem categoria · SP · 2017-06 · entrega: No prazo — "Comprei dois produtos e recebi apenas um." <br>`45d15060fb432a746bb28ca63deca435` · exemplo do tema entrega_parcial
- **[8]** nota 1 · cama mesa banho · RJ · 2018-04 · entrega: No prazo — "Entrega incompleta. Comprei 2 tapetes e so recebi um. Já reclamei e não tive resposta." <br>`1efffbf71e534f06957776cd3104b57b` · exemplo do tema entrega_parcial
- **[9]** nota 1 · construcao ferramentas construcao · RJ · 2018-01 · entrega: Atrasada — "Pessimo atendimento, sem canal de reclamação fornecedor" <br>`10b73c782535c2ca6f5df1188f3785a6` · exemplo do tema atendimento
- **[10]** nota 1 · cama mesa banho · RJ · 2017-12 · entrega: Atrasada — "Recebinum email, nele constava que houve um problema no transporte da minha encomenda, porém quando pedi um exclarecimento, simplesmente ignoraram." <br>`440fe2fd103011b48daf226749c457c0` · exemplo do tema atendimento

## Metadados: categoria

**Pergunta:** O que os clientes mais elogiam em produtos de beleza e saúde?

**Como foi entendida:** busca "O que os clientes elogiam" · filtros: nota 4-5; categoria: beleza_saude · tipo: frequência (contagem de temas)

**Resposta:**

O tema mais frequente é a entrega rápida, presente em 652 de 2440 (26,7%) avaliações, com elogios para o serviço entregue corretamente antes do prazo [1] e de forma rápida [2]. Em seguida, destaca-se o tema que recomenda a loja ou o produto, aparecendo em 525 de 2440 (21,5%) avaliações, onde os clientes afirmam que recomendam para conhecidos [3] e aprovam a compra [4]. O tema de boa qualidade é mencionado em 157 de 2440 (6,4%) avaliações, com clientes elogiando a boa qualidade do produto que superou expectativas [5].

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
- **[4]** nota 5 · beleza saude · SP · 2018-01 · entrega: No prazo — "Testando o produto! Tudo em ordem por enquanto! recomendo! Muito obrigado, lannister" <br>`0c006526930f7a0c3c01424836664db1` · exemplo do tema recomendacao
- **[5]** nota 5 · beleza saude · SP · 2018-04 · entrega: No prazo — "Muito bom. Produto de boa qualidade, ótima costura, superou minhas expectativas." <br>`650b166de480d4c326751c1efa14a232` · exemplo do tema qualidade_boa

## Limite: sem evidência na base

**Pergunta:** Os clientes elogiam o programa de cashback da loja?

**Como foi entendida:** busca "Os clientes elogiam o programa de cashback" · filtros: nota 4-5 · tipo: o que os clientes dizem

> Aviso do sistema: as avaliações encontradas não respondem bem à pergunta.

**Resposta:**

As avaliações fornecidas não mencionam ou fazem qualquer referência ao programa de cashback da loja.

## Limite: fora do escopo

**Pergunta:** Qual é a capital da França?

**Resposta:** Só consigo responder perguntas sobre o que os clientes escreveram nas avaliações da loja (produtos, entrega, atendimento, preços...).

*Motivo da recusa (Gemini):* A pergunta trata de conhecimentos gerais geográficos e não sobre a experiência de compra dos clientes da loja.
