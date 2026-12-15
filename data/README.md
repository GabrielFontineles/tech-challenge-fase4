# Dados

## Origem

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/data), no Kaggle: cerca de 100 mil pedidos feitos entre 2016 e 2018, com as avaliações escritas pelos clientes.

Os CSVs **não são versionados** neste repositório, por causa do tamanho (~120 MB) e da licença do Kaggle.

## Como obter

1. Entre no link acima (é preciso ter conta no Kaggle) e clique em **Download**.
2. Descompacte o `archive.zip` em `data/raw/`:

```bash
mkdir -p data/raw
unzip ~/Downloads/archive.zip -d data/raw
```

3. Confira se estes arquivos estão em `data/raw/`, que são os usados pelo projeto:

| Arquivo | Uso |
|---|---|
| `olist_order_reviews_dataset.csv` | Nota, título e comentário de cada avaliação |
| `olist_orders_dataset.csv` | Data da compra, status e datas de entrega (real e estimada) |
| `olist_order_items_dataset.csv` | Itens, preço e frete de cada pedido |
| `olist_products_dataset.csv` | Categoria de cada produto |
| `product_category_name_translation.csv` | Tradução das categorias para o inglês |
| `olist_customers_dataset.csv` | Estado do cliente |

## Pastas

| Pasta | Conteúdo | Versionada |
|---|---|---|
| `raw/` | CSVs originais da Olist | Não |
| `processed/` | Base de conhecimento (`avaliacoes.parquet`) e resumo de cada etapa (`resumo_base.json`) | Não (gerada por `src/knowledge_base/build_knowledge_base.py`) |
| `index/` | Índice vetorial | Não (gerado pelos scripts) |
