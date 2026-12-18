from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _texto_obrigatorio(valor, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(
            f"Campo obrigatório vazio: {campo} (recebido {valor!r})"
        )
    return valor.strip()


def normalizar_email(email):
    """A1: aplica TRIM; usa NULL quando ausente ou vazio após a limpeza."""
    if email is None or (isinstance(email, str) and not email.strip()):
        return None
    if isinstance(email, str):
        return email.strip()
    return email


def normalizar_estado(estado) -> str:
    """A2: aplica TRIM e UPPER; falha se não resultar em exatamente 2 letras."""
    if not isinstance(estado, str):
        raise ValueError(
            f"Estado inválido: esperado texto com 2 letras, recebido {estado!r}"
        )
    padronizado = estado.strip().upper()
    if len(padronizado) != 2 or not padronizado.isalpha():
        raise ValueError(
            f"Estado inválido: deve ter exatamente 2 letras, recebido {estado!r}"
        )
    return padronizado


def converter_data_pedido(data_pedido) -> str:
    """A3: converte DD/MM/AAAA ou AAAA-MM-DD para DATE (AAAA-MM-DD)."""
    if not isinstance(data_pedido, str):
        raise ValueError(
            f"Data de pedido inválida: esperado texto, recebido {data_pedido!r}"
        )
    texto = data_pedido.strip()
    if "/" in texto:
        return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d")
    return datetime.strptime(texto, "%Y-%m-%d").strftime("%Y-%m-%d")


def _converter_decimal_duas_casas(valor) -> Decimal:
    texto = str(valor).strip()
    if texto.upper().startswith("R$"):
        texto = texto[2:].strip()
    texto = texto.replace(",", ".")

    try:
        decimal = Decimal(texto)
    except (InvalidOperation, ValueError) as erro:
        raise ValueError(f"Valor monetario invalido: {valor}") from erro

    return decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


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

        cliente_limpo["nome"] = _texto_obrigatorio(
            cliente_limpo.get("nome"), "cliente.nome"
        )
        cliente_limpo["cidade"] = _texto_obrigatorio(
            cliente_limpo.get("cidade"), "cliente.cidade"
        )

        email = cliente_limpo.get("email")
        cliente_limpo["email"] = normalizar_email(email)
        if cliente_limpo["email"] is None:
            contadores["emails_nulos"] += 1

        estado = cliente_limpo.get("estado")
        estado_padronizado = normalizar_estado(estado)
        if estado_padronizado != estado:
            contadores["estados_padronizados"] += 1
        cliente_limpo["estado"] = estado_padronizado

        clientes_limpos.append(cliente_limpo)

    return clientes_limpos, contadores


def transformar_produtos(produtos: list[dict]) -> list[dict]:
    produtos_limpos = []
    for produto in produtos:
        produto_limpo = produto.copy()
        produto_limpo["nome"] = _texto_obrigatorio(
            produto_limpo.get("nome"), "produto.nome"
        )
        produto_limpo["categoria"] = _texto_obrigatorio(
            produto_limpo.get("categoria"), "produto.categoria"
        )
        produto_limpo["preco_base"] = _converter_decimal_duas_casas(
            produto_limpo.get("preco_base")
        )
        produtos_limpos.append(produto_limpo)
    return produtos_limpos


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

        pedido_limpo["status"] = _texto_obrigatorio(
            pedido_limpo.get("status"), "pedido.status"
        )

        data_pedido = pedido_limpo.get("data_pedido")
        if isinstance(data_pedido, str):
            pedido_limpo["data_pedido"] = converter_data_pedido(data_pedido)
            if "/" in data_pedido:
                contadores["datas_convertidas"] += 1

        valor_total = pedido_limpo.get("valor_total")
        if isinstance(valor_total, (str, Decimal, float, int)):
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
    valor_total_limpo: Decimal,
    itens_brutos: list[dict],
) -> tuple[list[dict], Decimal, bool]:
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
            Decimal(str(item["quantidade"])) * preco_unitario
        )

    valor_itens_decimal = valor_itens_decimal.quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    valor_total_decimal = Decimal(str(valor_total_limpo)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    divergente = abs(
        valor_total_decimal - valor_itens_decimal
    ) > Decimal("0.01")

    return itens_tratados, valor_itens_decimal, divergente
