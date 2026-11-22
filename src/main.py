import os
import sys

from dotenv import load_dotenv

from src.carga import (
    carregar_dados_idempotente,
    imprimir_resumo_acessivel,
    obter_conexao_pg,
    reconciliar_carga,
    salvar_relatorio_qualidade,
)
from src.extracao import extrair_rota_paginada, ler_produtos_csv
from src.transformacao import (
    processar_itens_e_divergencia,
    transformar_clientes,
    transformar_pedidos,
)


def _montar_tuplas(
    produtos: list[dict],
    clientes: list[dict],
    pedidos: list[dict],
) -> tuple[list[tuple], list[tuple], list[tuple], list[tuple], int, float]:
    produtos_tuplas = [
        (
            int(produto["produto_id"]),
            produto["nome"].strip(),
            produto["categoria"].strip(),
            round(float(str(produto["preco_base"]).replace(",", ".")), 2),
        )
        for produto in produtos
    ]

    clientes_tuplas = [
        (
            int(cliente["id"]),
            cliente["nome"].strip(),
            cliente.get("email"),
            cliente["cidade"].strip(),
            cliente["estado"].strip().upper(),
            cliente["cadastro_em"],
        )
        for cliente in clientes
    ]

    pedidos_tuplas = []
    itens_tuplas = []
    qtd_divergentes = 0
    soma_valor_itens = 0.0

    for pedido in pedidos:
        pedido_id = int(pedido["id"])
        valor_total = float(pedido["valor_total"])
        itens, valor_itens, divergente = processar_itens_e_divergencia(
            pedido_id,
            valor_total,
            pedido.get("itens", []),
        )

        qtd_divergentes += int(divergente)
        soma_valor_itens = round(soma_valor_itens + valor_itens, 2)
        pedidos_tuplas.append(
            (
                pedido_id,
                int(pedido["cliente_id"]),
                pedido["data_pedido"],
                pedido["status"].strip(),
                round(valor_total, 2),
                valor_itens,
                divergente,
            )
        )

        itens_tuplas.extend(
            (
                int(item["pedido_id"]),
                int(item["linha"]),
                int(item["produto_id"]),
                int(item["quantidade"]),
                item["preco_unitario"],
            )
            for item in itens
        )

    return (
        produtos_tuplas,
        clientes_tuplas,
        pedidos_tuplas,
        itens_tuplas,
        qtd_divergentes,
        soma_valor_itens,
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    load_dotenv()
    url_base = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

    clientes_brutos, paginas_clientes = extrair_rota_paginada(
        url_base, "clientes"
    )
    pedidos_brutos, paginas_pedidos = extrair_rota_paginada(
        url_base, "pedidos"
    )
    produtos_brutos = ler_produtos_csv("data/produtos.csv")

    clientes_limpos, cont_clientes = transformar_clientes(clientes_brutos)
    pedidos_limpos, cont_pedidos = transformar_pedidos(pedidos_brutos)

    (
        produtos_tuplas,
        clientes_tuplas,
        pedidos_tuplas,
        itens_tuplas,
        qtd_divergentes,
        soma_valor_itens_origem,
    ) = _montar_tuplas(
        produtos_brutos,
        clientes_limpos,
        pedidos_limpos,
    )

    conn = obter_conexao_pg()
    try:
        totais_carga = carregar_dados_idempotente(
            conn,
            produtos_tuplas,
            clientes_tuplas,
            pedidos_tuplas,
            itens_tuplas,
        )
        conn = obter_conexao_pg()
        soma_destino, diferenca = reconciliar_carga(
            conn,
            len(pedidos_tuplas),
            soma_valor_itens_origem,
        )
    finally:
        conn.close()

    resumo = {
        "clientes_paginas": paginas_clientes,
        "clientes_registros": len(clientes_brutos),
        "pedidos_paginas": paginas_pedidos,
        "pedidos_registros_brutos": len(pedidos_brutos),
        "pedidos_unicos": len(pedidos_tuplas),
        "repetidos_descartados": cont_pedidos[
            "repetidos_descartados"
        ],
        "emails_nulos": cont_clientes["emails_nulos"],
        "estados_padronizados": cont_clientes[
            "estados_padronizados"
        ],
        "datas_convertidas": cont_pedidos["datas_convertidas"],
        "valores_convertidos": cont_pedidos[
            "valores_convertidos"
        ],
        "carga_clientes": totais_carga["clientes"],
        "carga_produtos": totais_carga["produtos"],
        "carga_pedidos": totais_carga["pedidos"],
        "carga_itens": totais_carga["itens_pedido"],
        "soma_valor_itens_origem": soma_valor_itens_origem,
        "soma_valor_itens_destino": soma_destino,
        "diferenca": diferenca,
        "pedidos_divergentes": qtd_divergentes,
    }

    imprimir_resumo_acessivel(resumo)
    salvar_relatorio_qualidade(resumo)


if __name__ == "__main__":
    main()
