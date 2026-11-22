from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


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
        if email is None or (
            isinstance(email, str) and not email.strip()
        ):
            cliente_limpo["email"] = None
            contadores["emails_nulos"] += 1
        elif isinstance(email, str):
            cliente_limpo["email"] = email.strip()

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


def _converter_decimal_duas_casas(valor) -> float:
    texto = str(valor).strip()
    if texto.upper().startswith("R$"):
        texto = texto[2:].strip()
    texto = texto.replace(",", ".")

    try:
        decimal = Decimal(texto)
    except (InvalidOperation, ValueError) as erro:
        raise ValueError(f"Valor monetario invalido: {valor}") from erro

    return float(decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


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
                data_pedido.strip(), "%d/%m/%Y"
            ).strftime("%Y-%m-%d")
            contadores["datas_convertidas"] += 1

        valor_total = pedido_limpo.get("valor_total")
        if isinstance(valor_total, (str, float, int)):
            valor_convertido = _converter_decimal_duas_casas(valor_total)
            pedido_limpo["valor_total"] = valor_convertido
            if isinstance(valor_total, str) and (
                "," in valor_total or "R$" in valor_total.upper()
            ):
                contadores["valores_convertidos"] += 1

        pedidos_limpos.append(pedido_limpo)

    return pedidos_limpos, contadores


def processar_itens_e_divergencia(
    pedido_id: int,
    valor_total_limpo: float,
    itens_brutos: list[dict],
) -> tuple[list[dict], float, bool]:
    itens_tratados = []
    valor_itens_decimal = Decimal("0")

    for linha, item in enumerate(itens_brutos, start=1):
        item_tratado = item.copy()
        item_tratado["pedido_id"] = pedido_id
        item_tratado["linha"] = linha

        preco_unitario = _converter_decimal_duas_casas(
            item["preco_unitario"]
        )
        item_tratado["preco_unitario"] = preco_unitario
        itens_tratados.append(item_tratado)

        valor_itens_decimal += (
            Decimal(str(item["quantidade"]))
            * Decimal(str(preco_unitario))
        )

    valor_itens_decimal = valor_itens_decimal.quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    valor_itens = float(valor_itens_decimal)
    valor_total_decimal = Decimal(str(valor_total_limpo)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    divergente = abs(
        valor_total_decimal - valor_itens_decimal
    ) > Decimal("0.01")

    return itens_tratados, valor_itens, divergente