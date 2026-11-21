import sys

from src.extracao import extrair_rota_paginada, ler_produtos_csv


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    url_base = "http://127.0.0.1:8000"

    clientes, paginas_clientes = extrair_rota_paginada(url_base, "clientes")
    pedidos, paginas_pedidos = extrair_rota_paginada(url_base, "pedidos")
    produtos = ler_produtos_csv("data/produtos.csv")

    print(f"Clientes: {len(clientes)} ({paginas_clientes} páginas)")
    print(f"Pedidos: {len(pedidos)} ({paginas_pedidos} páginas)")
    print(f"Produtos CSV: {len(produtos)} registros")


if __name__ == "__main__":
    main()
