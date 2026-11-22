import csv
import json
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

from src.carga import obter_conexao_pg
from src.transformacao import (
    processar_itens_e_divergencia,
    transformar_pedidos,
)


def test_reconciliacao_contagem_e_soma():
    raiz = Path(__file__).resolve().parents[1]

    with (raiz / "data" / "produtos.csv").open(
        encoding="utf-8", newline=""
    ) as arquivo:
        produtos = list(csv.DictReader(arquivo))
    assert produtos

    with (raiz / "data" / "raw" / "pedidos.json").open(
        encoding="utf-8"
    ) as arquivo:
        pedidos_brutos = json.load(arquivo)

    pedidos_limpos, _ = transformar_pedidos(pedidos_brutos)
    soma_origem = Decimal("0")

    for pedido in pedidos_limpos:
        valor_total = Decimal(str(pedido["valor_total"]))
        _, valor_itens, _ = processar_itens_e_divergencia(
            int(pedido["id"]),
            float(valor_total),
            pedido.get("itens", []),
        )
        soma_origem += Decimal(str(valor_itens))

    load_dotenv()
    conn = obter_conexao_pg()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*), SUM(valor_itens) FROM pedidos"
            )
            qtd_destino, soma_destino = cur.fetchone()
    finally:
        conn.close()

    assert qtd_destino == len(pedidos_limpos)
    soma_destino_decimal = (
        Decimal("0")
        if soma_destino is None
        else Decimal(str(soma_destino))
    )
    diferenca = abs(soma_destino_decimal - soma_origem)
    assert diferenca <= Decimal("0.01")


def test_soma_vendas_mensais_igual_total_geral():
    load_dotenv()
    conn = obter_conexao_pg()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT TO_CHAR("
                "DATE_TRUNC('month', data_pedido), 'YYYY-MM') AS mes, "
                "SUM(valor_itens) AS total_vendas "
                "FROM pedidos "
                "GROUP BY 1 "
                "ORDER BY 1"
            )
            vendas_mensais = cur.fetchall()

            cur.execute("SELECT SUM(valor_itens) FROM pedidos")
            total_geral = cur.fetchone()[0]
    finally:
        conn.close()

    soma_mensal = sum(
        (Decimal(str(total_vendas)) for _, total_vendas in vendas_mensais),
        Decimal("0"),
    )
    total_geral_decimal = (
        Decimal("0")
        if total_geral is None
        else Decimal(str(total_geral))
    )
    assert soma_mensal == total_geral_decimal
