import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

_DIRETORIO_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def salvar_json_bruto(dados: list[dict], caminho_saida: str) -> None:
    caminho = Path(caminho_saida)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)


def extrair_rota_paginada(
    url_base: str,
    rota: str,
    page_size: int = 200,
    salvar_raw: bool = True,
) -> tuple[list[dict], int]:
    url_rota = f"{url_base.rstrip('/')}/{rota.lstrip('/')}"
    todos_os_itens: list[dict] = []
    page = 1
    total_pages: int | None = None

    while total_pages is None or page <= total_pages:
        url = f"{url_rota}?page={page}&page_size={page_size}"

        try:
            with urllib.request.urlopen(url, timeout=10) as resposta:
                if resposta.status != 200:
                    print(f"Erro ao consultar {url}: status HTTP {resposta.status}.")
                    raise SystemExit(1)
                dados = json.loads(resposta.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            print(f"Erro HTTP {erro.code} ao consultar {url}: {erro.reason}.")
            raise SystemExit(1) from None
        except urllib.error.URLError as erro:
            print(f"Não foi possível acessar a API em {url}: {erro.reason}.")
            raise SystemExit(1) from None
        except (UnicodeDecodeError, json.JSONDecodeError) as erro:
            print(f"Resposta inválida da API em {url}: {erro}.")
            raise SystemExit(1) from None

        if not isinstance(dados, dict):
            print(f"Resposta inválida da API em {url}: esperado um objeto JSON.")
            raise SystemExit(1)

        pagina_resposta = dados.get("page")
        paginas_resposta = dados.get("total_pages")
        itens_resposta = dados.get("items")
        if (
            isinstance(pagina_resposta, bool)
            or not isinstance(pagina_resposta, int)
            or pagina_resposta != page
            or isinstance(paginas_resposta, bool)
            or not isinstance(paginas_resposta, int)
            or paginas_resposta < 0
            or not isinstance(itens_resposta, list)
            or any(not isinstance(item, dict) for item in itens_resposta)
        ):
            print(f"Resposta inválida da API em {url}: campos de paginação ou items inválidos.")
            raise SystemExit(1)

        if total_pages is None:
            total_pages = paginas_resposta
        elif paginas_resposta != total_pages:
            print(f"Resposta inválida da API em {url}: total_pages mudou durante a extração.")
            raise SystemExit(1)

        todos_os_itens.extend(itens_resposta)
        page += 1

    if total_pages is None:
        print(f"Resposta inválida da API em {url_rota}: total_pages não foi informado.")
        raise SystemExit(1)

    if salvar_raw:
        nome_arquivo = rota.strip("/").split("/")[-1]
        if not nome_arquivo or not all(
            caractere.isalnum() or caractere in "_-" for caractere in nome_arquivo
        ):
            print(f"Rota inválida para salvar os dados brutos: {rota}.")
            raise SystemExit(1)

        caminho_saida = _DIRETORIO_RAW / f"{nome_arquivo}.json"
        try:
            salvar_json_bruto(todos_os_itens, str(caminho_saida))
        except OSError as erro:
            print(f"Não foi possível salvar os dados brutos em {caminho_saida}: {erro}.")
            raise SystemExit(1) from None

    return todos_os_itens, total_pages


def ler_produtos_csv(caminho_csv: str) -> list[dict]:
    with Path(caminho_csv).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))