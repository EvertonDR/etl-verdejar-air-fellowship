from datetime import datetime


def transformar_clientes(
    clientes: list[dict],
) -> tuple[list[dict], dict[str, int]]:
    clientes_limpos = []
    contadores = {
        "emails_nulos": 0,
        "estados_padronizados": 0,
    }

    for cliente in clientes:
        cliente_limpo = cliente.copy()

        email = cliente_limpo.get("email")
        if email is None or (isinstance(email, str) and not email.strip()):
            cliente_limpo["email"] = None
            contadores["emails_nulos"] += 1

        estado = cliente_limpo.get("estado")
        if isinstance(estado, str):
            estado_padronizado = estado.strip().upper()
            if estado_padronizado != estado:
                contadores["estados_padronizados"] += 1
            cliente_limpo["estado"] = estado_padronizado

        clientes_limpos.append(cliente_limpo)

    return clientes_limpos, contadores


def deduplicar_pedidos(
    pedidos_brutos: list[dict],
) -> tuple[list[dict], int]:
    pedidos_unicos = []
    ids_vistos = set()
    repetidos_descartados = 0

    for pedido in pedidos_brutos:
        pedido_id = pedido["id"]
        if pedido_id in ids_vistos:
            repetidos_descartados += 1
            continue
        ids_vistos.add(pedido_id)
        pedidos_unicos.append(pedido.copy())

    return pedidos_unicos, repetidos_descartados


def transformar_pedidos(
    pedidos: list[dict],
) -> tuple[list[dict], dict[str, int]]:
    pedidos_unicos, repetidos_descartados = deduplicar_pedidos(pedidos)
    pedidos_limpos = []
    contadores = {
        "datas_convertidas": 0,
        "valores_convertidos": 0,
        "repetidos_descartados": repetidos_descartados,
    }

    for pedido in pedidos_unicos:
        pedido_limpo = pedido.copy()

        data_pedido = pedido_limpo.get("data_pedido")
        if isinstance(data_pedido, str) and "/" in data_pedido:
            pedido_limpo["data_pedido"] = datetime.strptime(
                data_pedido, "%d/%m/%Y"
            ).strftime("%Y-%m-%d")
            contadores["datas_convertidas"] += 1

        valor_total = pedido_limpo.get("valor_total")
        if isinstance(valor_total, str) and "," in valor_total:
            pedido_limpo["valor_total"] = round(
                float(valor_total.replace(",", ".")), 2
            )
            contadores["valores_convertidos"] += 1

        pedidos_limpos.append(pedido_limpo)

    return pedidos_limpos, contadores


def processar_itens_e_divergencia(
    pedido_id: int,
    valor_total_limpo: float,
    itens_brutos: list[dict],
) -> tuple[list[dict], float, bool]:
    itens_tratados = []
    for linha, item in enumerate(itens_brutos, start=1):
        item_tratado = item.copy()
        item_tratado["pedido_id"] = pedido_id
        item_tratado["linha"] = linha
        itens_tratados.append(item_tratado)

    valor_itens = float(
        round(
            sum(
                item["quantidade"] * item["preco_unitario"]
                for item in itens_brutos
            ),
            2,
        )
    )
    divergente = abs(valor_total_limpo - valor_itens) > 0.01

    return itens_tratados, valor_itens, divergente