from decimal import Decimal

import pytest

from src.transformacao import (
    _converter_decimal_duas_casas,
    converter_data_pedido,
    deduplicar_pedidos,
    normalizar_email,
    normalizar_estado,
    processar_itens_e_divergencia,
    transformar_clientes,
    transformar_pedidos,
    transformar_produtos,
)


def test_a1_normalizar_email_nulo_vazio_e_valido():
    assert normalizar_email(None) is None
    assert normalizar_email("") is None
    assert normalizar_email("   ") is None
    assert normalizar_email(" ana@example.com ") == "ana@example.com"


def test_a1_email_nulo_vazio_e_valido():
    clientes = [
        {"id": 1, "nome": "Ana", "cidade": "Campinas", "email": None, "estado": "RS"},
        {"id": 2, "nome": "Ana", "cidade": "Campinas", "email": "", "estado": "RS"},
        {
            "id": 3,
            "nome": "Ana",
            "cidade": "Campinas",
            "email": "ana@example.com",
            "estado": "RS",
        },
    ]

    clientes_limpos, contadores = transformar_clientes(clientes)

    assert clientes_limpos[0]["email"] is None
    assert clientes_limpos[1]["email"] is None
    assert clientes_limpos[2]["email"] == "ana@example.com"
    assert contadores["emails_nulos"] == 2


def test_a2_normalizar_estado_trim_e_upper():
    assert normalizar_estado("rs") == "RS"
    assert normalizar_estado(" sp ") == "SP"
    assert normalizar_estado("RS") == "RS"


def test_a2_estado_rs_e_sp_em_maiusculas():
    clientes = [
        {"id": 1, "nome": "Ana", "cidade": "Campinas", "email": None, "estado": "rs"},
        {"id": 2, "nome": "Ana", "cidade": "Campinas", "email": None, "estado": " sp "},
    ]

    clientes_limpos, contadores = transformar_clientes(clientes)

    assert [cliente["estado"] for cliente in clientes_limpos] == ["RS", "SP"]
    assert contadores["estados_padronizados"] == 2


def test_a3_converter_data_ddmmaaaa_e_iso():
    assert converter_data_pedido("25/11/2026") == "2026-11-25"
    assert converter_data_pedido("2026-11-25") == "2026-11-25"


def test_a3_data_ddmmaaaa_e_data_iso():
    pedidos = [
        {
            "id": 1,
            "data_pedido": "25/11/2026",
            "status": "entregue",
            "valor_total": 10.0,
        },
        {
            "id": 2,
            "data_pedido": "2026-11-25",
            "status": "entregue",
            "valor_total": 20.0,
        },
    ]

    pedidos_limpos, contadores = transformar_pedidos(pedidos)

    assert [pedido["data_pedido"] for pedido in pedidos_limpos] == [
        "2026-11-25",
        "2026-11-25",
    ]
    assert contadores["datas_convertidas"] == 1


def test_a4_valor_com_virgula_e_float():
    pedidos = [
        {
            "id": 1,
            "data_pedido": "2026-11-25",
            "status": "entregue",
            "valor_total": "125,84",
        },
        {
            "id": 2,
            "data_pedido": "2026-11-25",
            "status": "entregue",
            "valor_total": 94.34,
        },
    ]

    pedidos_limpos, contadores = transformar_pedidos(pedidos)

    assert pedidos_limpos[0]["valor_total"] == Decimal("125.84")
    assert pedidos_limpos[1]["valor_total"] == Decimal("94.34")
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
        processar_itens_e_divergencia(42, Decimal("20.01"), itens)
    )

    assert [item["linha"] for item in itens_tratados] == [1, 2]
    assert valor_itens == Decimal("20.01")
    assert divergente is False

    _, valor_itens, divergente = processar_itens_e_divergencia(
        42,
        Decimal("10.01"),
        [{"quantidade": 1, "preco_unitario": 10.0}],
    )

    assert valor_itens == Decimal("10.00")
    assert divergente is False

    _, valor_itens, divergente = processar_itens_e_divergencia(
        42,
        Decimal("10.02"),
        [{"quantidade": 1, "preco_unitario": 10.0}],
    )

    assert valor_itens == Decimal("10.00")
    assert divergente is True


def test_valor_monetario_retorna_decimal():
    assert _converter_decimal_duas_casas("125,84") == Decimal("125.84")
    assert _converter_decimal_duas_casas("R$ 3.50") == Decimal("3.50")
    assert isinstance(_converter_decimal_duas_casas(94.34), Decimal)


@pytest.mark.parametrize("campo", ["nome", "cidade"])
def test_cliente_texto_obrigatorio_vazio_falha_lote(campo):
    cliente = {
        "id": 1,
        "nome": "Ana",
        "cidade": "Campinas",
        "email": None,
        "estado": "RS",
    }
    cliente[campo] = "   "

    with pytest.raises(ValueError):
        transformar_clientes([cliente])


def test_estado_com_tamanho_invalido_falha_lote():
    cliente = {
        "id": 1,
        "nome": "Ana",
        "cidade": "Campinas",
        "email": None,
        "estado": "RSD",
    }

    with pytest.raises(ValueError):
        transformar_clientes([cliente])


def test_pedido_status_obrigatorio_vazio_falha_lote():
    pedido = {
        "id": 1,
        "data_pedido": "2026-11-25",
        "status": "  ",
        "valor_total": 10.0,
    }

    with pytest.raises(ValueError):
        transformar_pedidos([pedido])


def test_produto_texto_obrigatorio_vazio_falha_lote():
    produtos = [
        {"produto_id": 1, "nome": "  ", "categoria": "folhas", "preco_base": "3.50"}
    ]

    with pytest.raises(ValueError):
        transformar_produtos(produtos)


def test_transformar_produtos_converte_preco_para_decimal():
    produtos = [
        {
            "produto_id": 1,
            "nome": " Alface crespa ",
            "categoria": " folhas ",
            "preco_base": "3,50",
        }
    ]

    produtos_limpos = transformar_produtos(produtos)

    assert produtos_limpos[0]["nome"] == "Alface crespa"
    assert produtos_limpos[0]["categoria"] == "folhas"
    assert produtos_limpos[0]["preco_base"] == Decimal("3.50")
