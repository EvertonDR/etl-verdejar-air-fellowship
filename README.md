# ETL Verdejar: Da API ao PostgreSQL

Pipeline de Engenharia de Dados desenvolvido para o Desafio Final do Bootcamp (AI-Driven Data Engineering). O sistema extrai registros de clientes e pedidos de uma API HTTP local e o catálogo de produtos de um arquivo CSV, aplica regras de qualidade e deduplicação, executa a carga idempotente em banco relacional e valida a integridade por meio de reconciliação matemática e testes automatizados.

---

## 1. Arquitetura e Organização do Repositório

Em conformidade com boas práticas de engenharia de software (separação de responsabilidades e isolamento entre código-fonte, infraestrutura e dados), a estrutura de diretórios sugerida no documento base foi adaptada da seguinte forma:

* `api/`: Isola o servidor HTTP local (`api_verdejar.py`) que simula o sistema legado da Verdejar, separando o serviço de origem da lógica do pipeline.
* `data/`: Armazena e versiona os insumos fornecidos (`clientes.json`, `pedidos.json`, `produtos.csv`). Somente a subpasta `data/raw/`, usada para dados brutos extraídos da API pelo ETL, é ignorada pelo Git.
* `database/`: Centraliza os scripts DDL (`schema.sql` e `schema_sqlite.sql`) e as consultas SQL de validação (`consultas_validacao.sql`).
* `scripts/`: Agrupa utilitários auxiliares que não fazem parte da execução recorrente do pipeline, como o gerador de dados sintéticos (`gerar_dados.py`).
* `src/`: Contém exclusivamente os módulos do pipeline ETL (`extracao.py`, `transformacao.py`, `carga.py` e o orquestrador `main.py`).
* `tests/`: Suíte de testes unitários e de reconciliação executados com `pytest`.
* `CONTRATO_DE_DADOS.md` e `COMO_USEI_IA.md`: Mantidos na raiz do repositório para facilitar o acesso direto durante a revisão.

---

## 2. Banco de Dados e Configuração do Ambiente

* **Caminho escolhido:** Caminho B — PostgreSQL via Docker, executado localmente
* **Biblioteca de conexão:** `psycopg` (v3)
* **Gestão de credenciais:** As credenciais de acesso ao banco são carregadas via variáveis de ambiente (arquivo `.env` baseado no `.env_example`), evitando exposição da senha no repositório.

Crie o arquivo `.env` a partir do modelo `.env_example` e ajuste os valores conforme o ambiente local:

```dotenv
API_BASE_URL=http://127.0.0.1:8000

DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=verdejar
DB_USER=postgres
DB_PASSWORD=defina_sua_senha
```

Neste cenário, o Docker publica o PostgreSQL na porta `5432` do computador local. Para executar o ETL fora do Docker, use `DB_HOST=127.0.0.1`. Não registre a senha real no `.env_example`; mantenha-a somente no `.env`, que está protegido pelo `.gitignore`.

### Como preparar o ambiente e subir o banco

1. **Criar ambiente virtual e instalar dependências:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Subir o PostgreSQL localmente com Docker:**
   ```powershell
   docker run --name verdejar-pg `
     -e POSTGRES_DB=verdejar `
     -e POSTGRES_USER=postgres `
     -e POSTGRES_PASSWORD=verdejar_secret `
     -p 5432:5432 `
     -d postgres:16
   ```

   Caso o contêiner já exista, apenas reinicie-o:

   ```powershell
   docker start verdejar-pg
   ```

3. **Aplicar o schema do banco:**

   No PowerShell, na raiz do projeto:

   ```powershell
   Get-Content -Raw database/schema.sql | docker exec -i verdejar-pg psql -U postgres -d verdejar
   ```

   Confirme a criação das tabelas:

   ```powershell
   docker exec -it verdejar-pg psql -U postgres -d verdejar -c "\dt"
   ```

### Gerar os dados de entrada

Os arquivos de entrada do projeto ficam em `data/`. Para gerar a massa diretamente nessa
pasta sem alterar o destino padrão do script:

```bash
python scripts/gerar_dados.py --saida data
```

O padrão original da API é `dados/`. Para servi-los a partir da pasta `data/` do projeto:

```bash
python api/api_verdejar.py --dados data
```

### Executar a extração

Com a API em execução, abra outro terminal na raiz do projeto e execute:

```powershell
python -m src.main
```

### Evidência da extração

```text
Clientes: 1000 (5 páginas)
Pedidos: 5100 (26 páginas)
Produtos CSV: 12 registros
```

### Transformação dos dados

As funções em `src/transformacao.py` recebem dados em memória, não acessam rede ou banco e preservam as entradas. `transformar_clientes` normaliza e-mails e estados. `transformar_pedidos` converte datas e valores e remove duplicatas, mantendo a primeira ocorrência. `deduplicar_pedidos` também pode ser chamada isoladamente para obter os pedidos únicos e o número de descartes.

`processar_itens_e_divergencia` adiciona `pedido_id` e `linha` sequencial aos itens, calcula `valor_itens` arredondado a duas casas e define `divergente` quando a diferença em relação a `valor_total` é maior que `0.01`.

Os contadores de transformação são `emails_nulos`, `estados_padronizados`, `datas_convertidas`, `valores_convertidos` e `repetidos_descartados`. Esses passos ainda não estão conectados ao `src/main.py`.
