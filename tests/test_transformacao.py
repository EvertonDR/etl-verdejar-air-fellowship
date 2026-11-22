from src.transformacao import (
    deduplicar_pedidos,
    processar_itens_e_divergencia,
    transformar_clientes,
    transformar_pedidos,
)


def test_a1_email_nulo_vazio_e_valido():
    clientes = [
        {"id": 1, "email": None, "estado": "RS"},
        {"id": 2, "email": "", "estado": "RS"},
        {"id": 3, "email": "ana@example.com", "estado": "RS"},
    ]

    clientes_limpos, contadores = transformar_clientes(clientes)

    assert clientes_limpos[0]["email"] is None
    assert clientes_limpos[1]["email"] is None
    assert clientes_limpos[2]["email"] == "ana@example.com"
    assert contadores["emails_nulos"] == 2


def test_a2_estado_rs_e_sp_em_maiusculas():
    clientes = [
        {"id": 1, "email": None, "estado": "rs"},
        {"id": 2, "email": None, "estado": " sp "},
    ]

    clientes_limpos, contadores = transformar_clientes(clientes)

    assert [cliente["estado"] for cliente in clientes_limpos] == ["RS", "SP"]
    assert contadores["estados_padronizados"] == 2


def test_a3_data_ddmmaaaa_e_data_iso():
    pedidos = [
        {"id": 1, "data_pedido": "25/11/2026", "valor_total": 10.0},
        {"id": 2, "data_pedido": "2026-11-25", "valor_total": 20.0},
    ]

    pedidos_limpos, contadores = transformar_pedidos(pedidos)

    assert [pedido["data_pedido"] for pedido in pedidos_limpos] == [
        "2026-11-25",
        "2026-11-25",
    ]
    assert contadores["datas_convertidas"] == 1


def test_a4_valor_com_virgula_e_float():
    pedidos = [
        {"id": 1, "data_pedido": "2026-11-25", "valor_total": "125,84"},
        {"id": 2, "data_pedido": "2026-11-25", "valor_total": 94.34},
    ]

    pedidos_limpos, contadores = transformar_pedidos(pedidos)

    assert pedidos_limpos[0]["valor_total"] == 125.84
    assert pedidos_limpos[1]["valor_total"] == 94.34
    assert contadores["valores_convertidos"] == 1


def test_a5_deduplicacao_mantem_primeira_ocorrencia():
    pedidos = [
        {"id": 1, "valor_total": 10.0},
        {"id": 2, "valor_total": 20.0},
        {"id": 1, "valor_total": 99.0},
    ]

    pedidos_unicos, repetidos_descartados = deduplicar_pedidos(pedidos)

    assert pedidos_unicos == [
        {"id": 1, "valor_total": 10.0},
        {"id": 2, "valor_total": 20.0},
    ]
    assert repetidos_descartados == 1


def test_a6_numera_itens_calcula_total_e_verifica_divergencia():
    itens = [
        {"produto_id": 2, "quantidade": 2, "preco_unitario": 5.0},
        {"produto_id": 9, "quantidade": 1, "preco_unitario": 10.01},
    ]

    itens_tratados, valor_itens, divergente = (
        processar_itens_e_divergencia(42, 20.01, itens)
    )

    assert [item["linha"] for item in itens_tratados] == [1, 2]
    assert valor_itens == 20.01
    assert divergente is False

    _, valor_itens, divergente = processar_itens_e_divergencia(
        42,
        10.01,
        [{"quantidade": 1, "preco_unitario": 10.0}],
    )

    assert valor_itens == 10.0
    assert divergente is False

    _, valor_itens, divergente = processar_itens_e_divergencia(
        42,
        10.02,
        [{"quantidade": 1, "preco_unitario": 10.0}],
    )

    assert valor_itens == 10.0
    assert divergente is True
