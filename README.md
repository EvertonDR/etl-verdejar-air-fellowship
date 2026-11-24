# ETL Verdejar

O projeto implementa um pipeline ETL em Python para extrair clientes e pedidos de uma API HTTP local, ler produtos de um arquivo CSV, aplicar transformacoes conforme o contrato de dados, carregar os registros no PostgreSQL e validar a integridade da carga.

## 1. Visao Geral e Arquitetura de Pastas

```text
.github/   pipeline de integracao continua (GitHub Actions)
api/       servidor HTTP local da Verdejar
data/raw/  arquivos JSON brutos gerados pela extracao
database/  schema PostgreSQL e consultas de validacao
scripts/   geracao da massa de dados
src/       extracao, transformacao, carga e orquestracao
tests/     testes unitarios e testes de reconciliacao
```

A separacao por responsabilidade reduz acoplamento:

- `.github/` contem o workflow do GitHub Actions para integracao continua (CI).
- `api/` representa o sistema legado de origem e fica isolado do processamento.
- `data/raw/` guarda os dados extraidos sem alterar os insumos fornecidos.
- `database/` concentra o DDL e as consultas analiticas.
- `scripts/` contem utilitarios independentes da execucao recorrente do ETL.
- `src/` separa extracao, transformacao, carga e reconcilacao.
- `tests/` permite validar cada parte com `pytest`, usando dados em memoria ou arquivos locais.
- `CONTRATO_DE_DADOS.md` documenta o esquema, os tipos e as regras A1 a A6.
- `COMO_USEI_IA.md` registra o uso de ferramentas de IA, as decisoes revisadas e os retrabalhos realizados.

## 2. Banco de Dados e Configuracao

- Caminho B: PostgreSQL 16 em Docker Desktop.
- Conexao Python: biblioteca `psycopg`.
- Configuracao local: arquivo `.env` criado a partir de `.env.example`.
- Estrutura do banco: `database/schema.sql`.

Exemplo de variaveis sem conter credenciais reais:

```dotenv
API_BASE_URL=http://127.0.0.1:8000
DB_HOST=127.0.0.1
DB_PORT=<porta-publicada>
DB_NAME=verdejar
DB_USER=<usuario>
DB_PASSWORD=<senha>
```

Subir o PostgreSQL 16:

```powershell
docker run --name verdejar-pg `
  -e POSTGRES_DB=verdejar `
  -e POSTGRES_USER=insira_seu_usuario `
  -e POSTGRES_PASSWORD=insira_sua_senha `
  -p <porta-local>:5432 `
  -d postgres:16
```

Aplicar o schema:

```powershell
Get-Content -Raw database/schema.sql | docker exec -i verdejar-pg psql -U insira_seu_usuario -d verdejar
```

### Executar consultas de validacao pelo VS Code

1. Instalar a extensao [PostgreSQL, da Microsoft](https://marketplace.visualstudio.com/items?itemName=ms-ossdata.vscode-pgsql) pelo Marketplace do VS Code.
2. Abrir a visualizacao PostgreSQL (`Ctrl+Alt+D`), selecionar **Add New Connection** e informar os dados do arquivo `.env`: servidor `DB_HOST`, porta `DB_PORT`, banco `DB_NAME`, usuario `DB_USER` e senha `DB_PASSWORD`. Para a configuracao Docker acima, o banco e `verdejar`.
3. Selecionar **Save & Connect**. Abrir `database/consultas_validacao.sql` e conectar o editor ao perfil criado usando o indicador de conexao no topo ou `Ctrl+Shift+C`.
4. Executar a consulta selecionada com `Ctrl+Shift+E` ou `Shift+Enter`. Sem selecao, o comando executa todo o conteudo do arquivo. Os resultados aparecem no painel **PostgreSQL Query Results**.

As consultas esperam que o schema tenha sido aplicado e que o ETL ja tenha carregado os dados.

## 3. Como Executar

Na raiz do projeto:

1. Criar e ativar o ambiente virtual:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Criar o arquivo `.env` a partir de `.env.example` e configurar o acesso ao banco.

3. Iniciar o banco PostgreSQL em Docker Desktop.

4. Iniciar a API local:

```powershell
python api/api_verdejar.py --dados data
```

5. Executar o ETL em outro terminal:

```powershell
python -m src.main
```

6. Executar os testes:

```powershell
python -m pytest -q
```

**Importante sobre os servicos e os testes:** mantenha o Docker Desktop e o container PostgreSQL em execucao durante o ETL e os testes. Inicie a API em outro terminal antes de executar `python -m src.main` e mantenha-a ativa ate o ETL terminar. Depois, a API pode ser encerrada, mas mantenha o PostgreSQL ativo ate concluir os testes.

O teste de `tests/test_reconciliacao.py` consulta o PostgreSQL real; para executa-lo, aplique o schema e carregue os dados pelo ETL antes de rodar a suite completa. Os testes de `tests/test_carga.py` e `tests/test_transformacao.py` nao precisam de banco e podem ser executados separadamente:

```powershell
python -m pytest tests/test_carga.py tests/test_transformacao.py -q
```

### Integracao Continua (CI)

O repositorio conta com um workflow automatizado em `.github/workflows/ci.yml` via GitHub Actions. A cada push ou pull request direcionado as branches principais, o pipeline:

1. Provisiona um container de servico oficial do PostgreSQL 16;
2. Aplica o DDL de `database/schema.sql`;
3. Inicia a API local `api_verdejar.py` e aguarda sua prontidao via `/saude`;
4. Executa a carga completa do ETL (`python -m src.main`);
5. Executa a suite de 15 testes do `pytest` validando transformacoes, carga e reconciliacao.

## 4. Estrategia de Idempotencia e Reconciliacao

A carga elimina os dados existentes na ordem inversa das dependencias:

```text
itens_pedido -> pedidos -> clientes -> produtos
```

Depois insere os novos registros na ordem direta:

```text
produtos -> clientes -> pedidos -> itens_pedido
```

Exclusoes e insercoes ocorrem em uma unica transacao. Falha em qualquer operacao desfaz o lote; uma execucao completa substitui integralmente o conteudo anterior.

A reconciliacao compara no PostgreSQL:

- quantidade de pedidos da origem e da tabela `pedidos`;
- soma de `valor_itens` da origem e da tabela `pedidos`.

A carga falha quando as contagens divergem ou a diferenca absoluta das somas supera `0.01`.

## 5. Evidencias de Validacao

### Execucao 1 do ETL

```text
extracao: clientes paginas=5 registros=1000
extracao: pedidos paginas=26 registros_brutos=5100
transformacao: pedidos_unicos=5000 repetidos_descartados=100
transformacao: emails_nulos=81 estados_padronizados=151 datas_convertidas=1037 valores_convertidos=1255
carga: clientes=1000 produtos=12 pedidos=5000 itens=12455
reconciliacao: soma_valor_itens_origem=311228.75 soma_valor_itens_destino=311228.75 diferenca=0.00
divergentes: 238 pedidos com valor_total diferente da soma dos itens
```

### Execucao 2 do ETL

```text
extracao: clientes paginas=5 registros=1000
extracao: pedidos paginas=26 registros_brutos=5100
transformacao: pedidos_unicos=5000 repetidos_descartados=100
transformacao: emails_nulos=81 estados_padronizados=151 datas_convertidas=1037 valores_convertidos=1255
carga: clientes=1000 produtos=12 pedidos=5000 itens=12455
reconciliacao: soma_valor_itens_origem=311228.75 soma_valor_itens_destino=311228.75 diferenca=0.00
divergentes: 238 pedidos com valor_total diferente da soma dos itens
```

As duas execucoes consecutivas produziram os mesmos contadores, confirmando o comportamento idempotente.

### Vendas por mes

```text
   mes   | qtd_pedidos | total_vendas
---------+-------------+--------------
 2026-01 |         488 |     30355.02
 2026-02 |         536 |     33855.86
 2026-03 |         487 |     30617.70
 2026-04 |         521 |     31170.96
 2026-05 |         512 |     30777.02
 2026-06 |         523 |     31557.73
 2026-07 |         519 |     32685.17
 2026-08 |         458 |     29260.04
 2026-09 |         476 |     29909.71
 2026-10 |         480 |     31039.54
(10 rows)
```

### Pedidos por estado

```text
 estado | qtd_pedidos
--------+-------------
 RS     |        1543
 SC     |        1127
 PR     |         974
 SP     |         880
 MG     |         476
(5 rows)
```

### Pedidos divergentes

```text
  id  | cliente_id | data_pedido | valor_total | valor_itens | diferenca
------+------------+-------------+-------------+-------------+-----------
    1 |        303 | 2026-02-19  |      125.84 |      130.84 |     -5.00
   51 |         23 | 2026-04-27  |       26.58 |       23.58 |      3.00
   71 |        962 | 2026-05-27  |      144.35 |      134.35 |     10.00
   81 |        198 | 2026-09-05  |       -1.84 |        3.16 |     -5.00
 106  |        973 | 2026-05-02  |       47.78 |       44.78 |      3.00
(238 rows)
```

### Prova da soma mensal

```text
 total_mensal | total_pedidos | diferenca | soma_confere
--------------+---------------+-----------+--------------
    311228.75 |     311228.75 |      0.00 | t
(1 row)
```

### Pytest

```text
...............                                                          [100%]
15 passed in 0.45s
```

## 6. Stretch (Opcional): Relatorio de Qualidade

Para fins de observabilidade e auditoria historica, o pipeline gera automaticamente o arquivo `relatorio_qualidade.csv` na raiz do projeto ao termino de cada execucao. O arquivo registra a data e hora (`data_hora`) e os contadores de qualidade tratados nas transformacoes (`emails_nulos`, `estados_padronizados`, `datas_convertidas`, `valores_convertidos`, `repetidos_descartados`, `pedidos_divergentes`). Execucoes subsequentes realizam append no historico, mantendo a rastreabilidade temporal dos dados processados.

