import csv
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg


def obter_conexao_pg() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


def carregar_dados_idempotente(
    conn: psycopg.Connection,
    produtos: list[tuple],
    clientes: list[tuple],  
    pedidos: list[tuple],
    itens_pedido: list[tuple],
) -> dict[str, int]:
    with conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM itens_pedido")
            cur.execute("DELETE FROM pedidos")
            cur.execute("DELETE FROM clientes")
            cur.execute("DELETE FROM produtos")

            cur.executemany(
                "INSERT INTO produtos (produto_id, nome, categoria, preco_base) "
                "VALUES (%s, %s, %s, %s)",
                produtos,
            )
            cur.executemany(
                "INSERT INTO clientes "
                "(id, nome, email, cidade, estado, cadastro_em) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                clientes,
            )
            cur.executemany(
                "INSERT INTO pedidos "
                "(id, cliente_id, data_pedido, status, valor_total, "
                "valor_itens, divergente) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                pedidos,
            )
            cur.executemany(
                "INSERT INTO itens_pedido "
                "(pedido_id, linha, produto_id, quantidade, preco_unitario) "
                "VALUES (%s, %s, %s, %s, %s)",
                itens_pedido,
            )

    return {
        "produtos": len(produtos),
        "clientes": len(clientes),
        "pedidos": len(pedidos),
        "itens_pedido": len(itens_pedido),
    }


def reconciliar_carga(
    conn: psycopg.Connection,
    qtd_pedidos_origem: int,
    soma_valor_itens_origem: Decimal,
) -> tuple[Decimal, Decimal]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*), COALESCE(SUM(valor_itens), 0) FROM pedidos;"
        )
        qtd_pedidos_destino, soma_valor_itens_destino = cur.fetchone()

    soma_destino = Decimal(str(soma_valor_itens_destino))
    soma_origem = Decimal(str(soma_valor_itens_origem))
    diferenca = abs(soma_destino - soma_origem)

    if qtd_pedidos_destino != qtd_pedidos_origem:
        raise ValueError(
            "Divergencia na contagem de pedidos: "
            f"origem={qtd_pedidos_origem}, destino={qtd_pedidos_destino}"
        )

    if diferenca > Decimal("0.01"):
        raise ValueError(
            "Divergencia na soma de valor_itens: "
            f"origem={soma_origem:.2f}, "
            f"destino={soma_destino:.2f}"
        )

    return soma_destino, diferenca


def imprimir_resumo_acessivel(resumo: dict) -> None:
    print(
        "extracao: "
        f"clientes paginas={resumo['clientes_paginas']} "
        f"registros={resumo['clientes_registros']}"
    )
    print(
        "extracao: "
        f"pedidos paginas={resumo['pedidos_paginas']} "
        f"registros_brutos={resumo['pedidos_registros_brutos']}"
    )
    print(
        "transformacao: "
        f"pedidos_unicos={resumo['pedidos_unicos']} "
        f"repetidos_descartados={resumo['repetidos_descartados']}"
    )
    print(
        "transformacao: "
        f"emails_nulos={resumo['emails_nulos']} "
        f"estados_padronizados={resumo['estados_padronizados']} "
        f"datas_convertidas={resumo['datas_convertidas']} "
        f"valores_convertidos={resumo['valores_convertidos']}"
    )
    print(
        "carga: "
        f"clientes={resumo['carga_clientes']} "
        f"produtos={resumo['carga_produtos']} "
        f"pedidos={resumo['carga_pedidos']} "
        f"itens={resumo['carga_itens']}"
    )
    print(
        "reconciliacao: "
        f"soma_valor_itens_origem={resumo['soma_valor_itens_origem']:.2f} "
        f"soma_valor_itens_destino={resumo['soma_valor_itens_destino']:.2f} "
        f"diferenca={resumo['diferenca']:.2f}"
    )
    print(
        f"divergentes: {resumo['pedidos_divergentes']} "
        "pedidos com valor_total diferente da soma dos itens"
    )


def salvar_relatorio_qualidade(
    resumo: dict, caminho_csv: str = "relatorio_qualidade.csv"
) -> Path:
    caminho = Path(caminho_csv)
    arquivo_existe = caminho.exists()

    cabecalho = [
        "data_hora",
        "emails_nulos",
        "estados_padronizados",
        "datas_convertidas",
        "valores_convertidos",
        "repetidos_descartados",
        "pedidos_divergentes",
    ]

    linha = [
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        resumo["emails_nulos"],
        resumo["estados_padronizados"],
        resumo["datas_convertidas"],
        resumo["valores_convertidos"],
        resumo["repetidos_descartados"],
        resumo["pedidos_divergentes"],
    ]

    with caminho.open("a", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        if not arquivo_existe:
            escritor.writerow(cabecalho)
        escritor.writerow(linha)

    return caminho
