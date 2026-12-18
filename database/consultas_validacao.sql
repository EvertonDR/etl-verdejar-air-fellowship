-- 1. Total de vendas por mês
SELECT TO_CHAR(DATE_TRUNC('month', data_pedido), 'YYYY-MM') AS mes,
       COUNT(*) AS qtd_pedidos,
       SUM(valor_itens) AS total_vendas
FROM pedidos
GROUP BY 1
ORDER BY 1;

-- 2. Quantidade de pedidos por estado
SELECT c.estado,
       COUNT(p.id) AS qtd_pedidos
FROM pedidos p
JOIN clientes c ON p.cliente_id = c.id
GROUP BY c.estado
ORDER BY qtd_pedidos DESC;

-- 3. Pedidos divergentes (onde valor_total difere de valor_itens)
SELECT id, cliente_id, data_pedido, valor_total, valor_itens,
       (valor_total - valor_itens) AS diferenca
FROM pedidos
WHERE divergente = TRUE
ORDER BY id;

-- 4. Teste de consulta: a soma dos meses deve bater com a soma geral da tabela
WITH vendas_mensais AS (
    SELECT DATE_TRUNC('month', data_pedido) AS mes,
           SUM(valor_itens) AS total_mes
    FROM pedidos
    GROUP BY 1
),
totais AS (
    SELECT (SELECT SUM(total_mes) FROM vendas_mensais) AS total_mensal,
           (SELECT SUM(valor_itens) FROM pedidos) AS total_pedidos
)
SELECT total_mensal,
       total_pedidos,
       (total_mensal - total_pedidos) AS diferenca,
       (total_mensal = total_pedidos) AS soma_confere
FROM totais;
