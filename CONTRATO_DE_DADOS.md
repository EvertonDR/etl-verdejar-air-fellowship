## `clientes`

| Campo | Tipo no PostgreSQL | Obrigatoriedade | Regra de Transformação |
|---|---|---|---|
| `id` | `INTEGER` | Obrigatório; chave primária | Preservar o identificador de origem. |
| `nome` | `TEXT` | Obrigatório (`NOT NULL`) | Aplicar `TRIM`; se ficar vazio, falhar o lote. |
| `email` | `TEXT` | Opcional (`NULL` permitido) | A1: aplicar `TRIM`; usar `NULL` quando ausente ou vazio após a limpeza. |
| `cidade` | `TEXT` | Obrigatório (`NOT NULL`) | Aplicar `TRIM`; se ficar vazio, falhar o lote. |
| `estado` | `CHAR(2)` | Obrigatório (`NOT NULL`) | A2: aplicar `TRIM` e converter para maiúsculas com `UPPER`; se não resultar em exatamente dois caracteres, falhar o lote. |
| `cadastro_em` | `DATE` | Obrigatório (`NOT NULL`) | Converter para `DATE` no formato `AAAA-MM-DD`. |

## `produtos`

| Campo | Tipo no PostgreSQL | Obrigatoriedade | Regra de Transformação |
|---|---|---|---|
| `produto_id` | `INTEGER` | Obrigatório; chave primária | Preservar o identificador de origem. |
| `nome` | `TEXT` | Obrigatório (`NOT NULL`) | Aplicar `TRIM`; se ficar vazio, falhar o lote. |
| `categoria` | `TEXT` | Obrigatório (`NOT NULL`) | Aplicar `TRIM`; se ficar vazio, falhar o lote. |
| `preco_base` | `NUMERIC(10,2)` | Obrigatório (`NOT NULL`) | Converter para valor numérico com duas casas decimais; arredondar com `ROUND_HALF_UP` e remover o prefixo `R$` e espaços, se presentes. |

## `pedidos`

| Campo | Tipo no PostgreSQL | Obrigatoriedade | Regra de Transformação |
|---|---|---|---|
| `id` | `INTEGER` | Obrigatório; chave primária | A5: deduplicar pelo identificador, mantendo a primeira ocorrência na ordem em que os registros são recebidos da API (ordem das páginas e dos itens em cada página). |
| `cliente_id` | `INTEGER` | Obrigatório (`NOT NULL`); chave estrangeira para `clientes.id` | Preservar o identificador do cliente. |
| `data_pedido` | `DATE` | Obrigatório (`NOT NULL`) | A3: converter datas nos formatos `DD/MM/AAAA` ou `AAAA-MM-DD` para `DATE`. |
| `status` | `TEXT` | Obrigatório (`NOT NULL`) | Aplicar `TRIM`; se ficar vazio, falhar o lote. |
| `valor_total` | `NUMERIC(12,2)` | Obrigatório (`NOT NULL`) | A4: converter texto com vírgula decimal ou valor numérico para duas casas decimais com `ROUND_HALF_UP`; remover o prefixo `R$` e espaços, se presentes. |
| `valor_itens` | `NUMERIC(12,2)` | Obrigatório (`NOT NULL`) | A6: calcular a soma de `quantidade * preco_unitario` dos itens do pedido, usando valores arredondados para duas casas decimais. |
| `divergente` | `BOOLEAN` | Obrigatório (`NOT NULL`); padrão `FALSE` | A6: `TRUE` se `|valor_total - valor_itens| > 0.01`; caso contrário, `FALSE`. |

## `itens_pedido`

| Campo | Tipo no PostgreSQL | Obrigatoriedade | Regra de Transformação |
|---|---|---|---|
| `pedido_id` | `INTEGER` | Obrigatório (`NOT NULL`); parte da chave primária composta e chave estrangeira para `pedidos.id` | Usar o identificador do pedido correspondente. |
| `linha` | `INTEGER` | Obrigatório (`NOT NULL`); parte da chave primária composta | A6: numerar sequencialmente os itens de cada pedido, a partir de 1, seguindo a ordem dos itens no array do pedido recebido da API. |
| `produto_id` | `INTEGER` | Obrigatório (`NOT NULL`); chave estrangeira para `produtos.produto_id` | Preservar o identificador do produto. |
| `quantidade` | `INTEGER` | Obrigatório (`NOT NULL`) | Preservar a quantidade de origem. |
| `preco_unitario` | `NUMERIC(10,2)` | Obrigatório (`NOT NULL`) | Converter para valor numérico com duas casas decimais; arredondar com `ROUND_HALF_UP` e remover o prefixo `R$` e espaços, se presentes. |

## Normalização de valores monetários

Para `preco_base`, `valor_total` e `preco_unitario`, valores com mais de duas casas
decimais são arredondados com `ROUND_HALF_UP`. O prefixo `R$` e espaços ao redor do
valor são removidos antes da conversão. Valores que não possam ser convertidos após essa
limpeza são inválidos.

## Política de ordenação e erros

A ordem de recebimento da API é a ordem das páginas, seguida pela ordem dos registros
no array `items` de cada página. Essa ordem determina qual duplicata de `pedidos.id`
é mantida (primeira ocorrência). Para `itens_pedido.linha`, vale a ordem dos itens no
array `itens` de cada pedido.

Campos `TEXT` obrigatórios são submetidos a `TRIM`; se ficarem vazios, o lote falha.
Tipos inválidos, valores monetários inválidos e violações de chave estrangeira também
interrompem o lote/carga. Registros inválidos não são enviados a uma área de quarentena.