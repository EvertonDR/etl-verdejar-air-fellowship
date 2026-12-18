from decimal import Decimal
from unittest.mock import MagicMock, patch

from src.carga import (
    carregar_dados_idempotente,
    imprimir_resumo_acessivel,
    obter_conexao_pg,
    reconciliar_carga,
    salvar_relatorio_qualidade,
)


@patch("src.carga.psycopg.connect")
@patch("src.carga.os.getenv")
def test_obter_conexao_pg_le_variaveis_e_repassa_parametros(mock_getenv, mock_connect):
    mock_getenv.side_effect = lambda chave: {
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DB_NAME": "verdejar",
        "DB_USER": "etl",
        "DB_PASSWORD": "secret",
    }[chave]

    conexao = obter_conexao_pg()

    mock_connect.assert_called_once_with(
        host="localhost",
        port="5432",
        dbname="verdejar",
        user="etl",
        password="secret",
    )
    assert conexao is mock_connect.return_value


def test_carregar_dados_idempotente_executa_transacao_e_insercoes_na_ordem():
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor

    produtos = [(1, "Cafe", "bebidas", Decimal("10.50"))]
    clientes = [
        (
            1,
            "Ana",
            "ana@example.com",
            "Campinas",
            "SP",
            "2026-02-19",
        )
    ]
    pedidos = [
        (
            10,
            1,
            "2026-02-19",
            "entregue",
            Decimal("20.50"),
            Decimal("20.50"),
            False,
        )
    ]
    itens_pedido = [(10, 1, 1, 2, Decimal("10.25"))]

    contagens = carregar_dados_idempotente(
        conn, produtos, clientes, pedidos, itens_pedido
    )

    assert conn.__enter__.call_count == 1
    assert conn.__exit__.call_count == 1
    assert [chamada.args[0] for chamada in cursor.execute.call_args_list] == [
        "DELETE FROM itens_pedido",
        "DELETE FROM pedidos",
        "DELETE FROM clientes",
        "DELETE FROM produtos",
    ]
    assert cursor.executemany.call_count == 4
    assert cursor.executemany.call_args_list[0].args[1] is produtos
    assert cursor.executemany.call_args_list[1].args[1] is clientes
    assert cursor.executemany.call_args_list[2].args[1] is pedidos
    assert cursor.executemany.call_args_list[3].args[1] is itens_pedido
    assert contagens == {
        "produtos": 1,
        "clientes": 1,
        "pedidos": 1,
        "itens_pedido": 1,
    }


def test_reconciliar_carga_retoma_soma_e_diferenca_quando_confere():
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    cursor.fetchone.return_value = (2, Decimal("30.50"))

    resultado = reconciliar_carga(conn, 2, Decimal("30.50"))

    cursor.execute.assert_called_once_with(
        "SELECT COUNT(*), COALESCE(SUM(valor_itens), 0) FROM pedidos;"
    )
    assert resultado == (Decimal("30.50"), Decimal("0.00"))


def test_reconciliar_carga_levanta_value_error_na_contagem_divergente():
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    cursor.fetchone.return_value = (1, Decimal("10.00"))

    try:
        reconciliar_carga(conn, 2, Decimal("10.00"))
    except ValueError as erro:
        assert "contagem de pedidos" in str(erro)
    else:
        raise AssertionError("Era esperado ValueError")


def test_reconciliar_carga_levanta_value_error_na_soma_divergente():
    conn = MagicMock()
    cursor = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    cursor.fetchone.return_value = (2, Decimal("10.02"))

    try:
        reconciliar_carga(conn, 2, Decimal("10.00"))
    except ValueError as erro:
        assert "soma de valor_itens" in str(erro)
    else:
        raise AssertionError("Era esperado ValueError")


def test_imprimir_resumo_acessivel_imprime_exatamente_sete_linhas(capsys):
    resumo = {
        "clientes_paginas": 1,
        "clientes_registros": 2,
        "pedidos_paginas": 2,
        "pedidos_registros_brutos": 3,
        "pedidos_unicos": 2,
        "repetidos_descartados": 1,
        "emails_nulos": 1,
        "estados_padronizados": 2,
        "datas_convertidas": 3,
        "valores_convertidos": 2,
        "carga_clientes": 2,
        "carga_produtos": 4,
        "carga_pedidos": 2,
        "carga_itens": 5,
        "soma_valor_itens_origem": 30.5,
        "soma_valor_itens_destino": 30.5,
        "diferenca": 0.0,
        "pedidos_divergentes": 1,
    }

    imprimir_resumo_acessivel(resumo)

    saida = capsys.readouterr().out
    assert saida.splitlines() == [
        "extracao: clientes paginas=1 registros=2",
        "extracao: pedidos paginas=2 registros_brutos=3",
        "transformacao: pedidos_unicos=2 repetidos_descartados=1",
        (
            "transformacao: emails_nulos=1 estados_padronizados=2 "
            "datas_convertidas=3 valores_convertidos=2"
        ),
        "carga: clientes=2 produtos=4 pedidos=2 itens=5",
        (
            "reconciliacao: soma_valor_itens_origem=30.50 "
            "soma_valor_itens_destino=30.50 diferenca=0.00"
        ),
        "divergentes: 1 pedidos com valor_total diferente da soma dos itens",
    ]


def test_salvar_relatorio_qualidade_cria_e_anexa_linhas(tmp_path):
    caminho_csv = tmp_path / "relatorio_teste.csv"
    resumo = {
        "emails_nulos": 81,
        "estados_padronizados": 151,
        "datas_convertidas": 1037,
        "valores_convertidos": 1255,
        "repetidos_descartados": 100,
        "pedidos_divergentes": 238,
    }

    salvar_relatorio_qualidade(resumo, str(caminho_csv))
    salvar_relatorio_qualidade(resumo, str(caminho_csv))

    linhas = caminho_csv.read_text(encoding="utf-8").strip().splitlines()
    assert len(linhas) == 3
    assert (
        "data_hora,emails_nulos,estados_padronizados,datas_convertidas,"
        "valores_convertidos,repetidos_descartados,pedidos_divergentes"
    ) == linhas[0]
    assert "81,151,1037,1255,100,238" in linhas[1]
    assert "81,151,1037,1255,100,238" in linhas[2]

