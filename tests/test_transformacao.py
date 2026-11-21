from src.transformacao import (
    deduplicar_pedidos,
    processar_itens_e_divergencia,
    transformar_clientes,
    transformar_pedidos,
)


def test_transformar_clientes_normaliza_email_e_estado_sem_alterar_entrada():
    clientes = [
        {"id": 1, "email": None, "estado": "rs"},
        {"id": 2, "email": "  ", "estado": " SC "},
        {"id": 3, "email": "ana@example.com", "estado": "RS"},
    ]
    clientes_originais = [cliente.copy() for cliente in clientes]

    clientes_limpos, contadores = transformar_clientes(clientes)

    assert clientes == clientes_originais
    assert [cliente["email"] for cliente in clientes_limpos] == [
        None,
        None,
        "ana@example.com",
    ]
    assert [cliente["estado"] for cliente in clientes_limpos] == ["RS", "SC", "RS"]
    assert contadores == {"emails_nulos": 2, "estados_padronizados": 2}


def test_transformar_pedidos_normaliza_e_descarta_duplicatas():
    pedidos = [
        {"id": 1, "data_pedido": "2026-02-19", "valor_total": 12.5},
        {"id": 2, "data_pedido": "19/02/2026", "valor_total": "125,84"},
        {"id": 2, "data_pedido": "20/02/2026", "valor_total": "999,99"},
    ]
    pedidos_originais = [pedido.copy() for pedido in pedidos]

    pedidos_limpos, contadores = transformar_pedidos(pedidos)

    assert pedidos == pedidos_originais
    assert pedidos_limpos == [
        {"id": 1, "data_pedido": "2026-02-19", "valor_total": 12.5},
        {"id": 2, "data_pedido": "2026-02-19", "valor_total": 125.84},
    ]
    assert contadores == {
        "datas_convertidas": 1,
        "valores_convertidos": 1,
        "repetidos_descartados": 1,
    }


def test_deduplicar_pedidos_preserva_primeira_ocorrencia():
    pedidos = [
        {"id": 1, "valor_total": 10.0},
        {"id": 2, "valor_total": 20.0},
        {"id": 1, "valor_total": 99.0},
    ]
    pedidos_originais = [pedido.copy() for pedido in pedidos]

    pedidos_unicos, repetidos_descartados = deduplicar_pedidos(pedidos)

    assert pedidos == pedidos_originais
    assert pedidos_unicos == pedidos[:2]
    assert pedidos_unicos[0] is not pedidos[0]
    assert repetidos_descartados == 1


def test_processar_itens_numera_calcula_total_e_divergencia():
    itens = [
        {"produto_id": 2, "quantidade": 3, "preco_unitario": 4.3},
        {"produto_id": 9, "quantidade": 2, "preco_unitario": 15.86},
    ]
    itens_originais = [item.copy() for item in itens]

    itens_tratados, valor_itens, divergente = processar_itens_e_divergencia(
        42, 44.62, itens
    )

    assert itens == itens_originais
    assert itens_tratados == [
        {
            "produto_id": 2,
            "quantidade": 3,
            "preco_unitario": 4.3,
            "pedido_id": 42,
            "linha": 1,
        },
        {
            "produto_id": 9,
            "quantidade": 2,
            "preco_unitario": 15.86,
            "pedido_id": 42,
            "linha": 2,
        },
    ]
    assert valor_itens == 44.62
    assert divergente is False


def test_processar_itens_nao_marca_diferenca_de_um_centavo_como_divergente():
    _, valor_itens, divergente = processar_itens_e_divergencia(
        1, 10.01, [{"quantidade": 1, "preco_unitario": 10.0}]
    )

    assert valor_itens == 10.0
    assert divergente is False


def test_processar_itens_marca_diferenca_maior_que_um_centavo_como_divergente():
    _, _, divergente = processar_itens_e_divergencia(
        1, 10.02, [{"quantidade": 1, "preco_unitario": 10.0}]
    )

    assert divergente is True
