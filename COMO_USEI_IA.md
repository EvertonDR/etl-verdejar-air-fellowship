# Como Usei IA — Registro de Delegação e Validação

* **Ferramentas utilizadas:** Gemini (estruturação inicial) e Copilot SDK no VS Code (configuração e extração).

---

## Sugestões aceitas

### Consulta sobre configuração de variáveis de ambiente
* **O que foi pedido:** Solicitei a configuração necessária para os arquivos `.env` e `.env_example`, incluindo a URL da API local e as credenciais do PostgreSQL.
* **Trecho/Decisão aceita:** Configuração da `API_BASE_URL` como `http://127.0.0.1:8000` e das variáveis `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` e `DB_PASSWORD`. Para o PostgreSQL executado localmente em Docker e acessado pelo ETL fora do container, o `DB_HOST` é `127.0.0.1`.
* **Justificativa da decisão:** A configuração separa a URL da API e os dados de conexão do código-fonte, mantendo no `.env` as informações locais e utilizando valores genéricos no arquivo de exemplo.
* **Como foi validado:** Antes da alteração, revisei os arquivos atuais do projeto, confirmei que a API local usa a porta `8000`, identifiquei que o PostgreSQL será executado em Docker localmente e confirmei que o `.gitignore` protege o arquivo `.env`.

### Extração de dados
* **Pedido:** Paginar a API, salvar os JSONs em `data/raw/` e ler o CSV, sem transformação ou acesso ao banco.
* **Decisões:** O salvamento foi separado em `salvar_json_bruto` e pode ser desativado com `salvar_raw=False`. A leitura do CSV retorna os valores como texto, sem conversões ou validações extras.
* **Validação:** Testei a gravação JSON, a criação de diretórios e a leitura do CSV; o Pylance não apontou erros.

### Orquestrador principal
* **Implementação:** `src/main.py` extrai clientes e pedidos, lê os produtos do CSV e imprime as contagens. `src/__init__.py` marca `src` como pacote Python.
* **Execução:** O pipeline deve ser iniciado na raiz do projeto com `python -m src.main`, mantendo as importações e os caminhos de dados consistentes.
* **Escopo atual:** O orquestrador executa somente a extração e a leitura dos produtos; transformação e carga ainda não estão incluídas.

### Transformação dos dados
* **Pedido:** Criar funções puras que recebem dados em memória, limpam clientes e pedidos, processam seus itens e retornam resultados e contadores, sem acessar rede ou banco.
* **Implementação:** `transformar_clientes` converte e-mails nulos ou vazios em `None` e padroniza estados. `transformar_pedidos` converte datas `DD/MM/AAAA` para ISO, valores com vírgula para `float` com duas casas e reutiliza `deduplicar_pedidos`, que mantém a primeira ocorrência de cada ID. `processar_itens_e_divergencia` acrescenta `pedido_id` e numera itens desde 1, calcula `valor_itens` e marca divergência quando a diferença para `valor_total` excede `0.01`. As funções retornam novos registros e não alteram as entradas.
* **Contadores/resultados:** São retornados os contadores `emails_nulos`, `estados_padronizados`, `datas_convertidas`, `valores_convertidos` e `repetidos_descartados`; o processamento dos itens retorna também `valor_itens` e `divergente`.
* **Validação:** `python -m pytest -q tests/test_transformacao.py` executou seis testes com sucesso, cobrindo normalização, preservação da entrada, deduplicação, numeração, cálculo e o limite de divergência.
* **Escopo:** Essas funções ainda não foram conectadas ao `src/main.py`; o orquestrador atual executa somente a extração e a leitura do CSV.

### 1. Estruturação de diretórios e scaffolding inicial do projeto
* **O que foi pedido:** Solicitei a estruturação inicial de pastas e arquivos de configuração (`.gitignore`, `.env.example`, `requirements.txt`) para organizar o projeto antes de iniciar a codificação do ETL.
* **Trecho/Decisão aceita:** Criação da árvore separada por responsabilidades (`api/`, `data/`, `database/`, `scripts/`, `src/`, `tests/`), além dos comandos shell para inicializar os arquivos base e o `.gitignore` ignorando apenas os dados extraídos em `data/raw/` e o `.env`, sem ignorar os insumos fornecidos em `data/`.
* **Justificativa da decisão:** Embora o guia sugerisse agrupar os insumos em uma única pasta `insumos/`, optei por aplicar boas práticas de engenharia de software separando a API externa (`api/`), os esquemas SQL (`database/`), os dados (`data/`) e o código-fonte (`src/`). A sugestão da IA atendeu exatamente a essa arquitetura sem gerar código de negócio pronto.
* **Como foi validado:** Confirmei que `data/clientes.json`, `data/pedidos.json` e `data/produtos.csv` permanecem versionáveis e que apenas os arquivos extraídos em `data/raw/` são ignorados. O `.gitkeep` mantém a pasta `raw/` no repositório.

### 2. Formatação e organização técnica do `README.md`
* **O que foi pedido:** Solicitei à IA a estruturação e formatação em Markdown do `README.md` do projeto a partir dos passos e decisões arquiteturais que eu defini previamente.
* **Trecho/Decisão aceita:** Template organizado em seções lógicas (Arquitetura e Organização, Banco de Dados e Ambiente, Execução, Estratégia de Idempotência e Evidências de Validação), incluindo a justificativa formal para a adaptação da estrutura de pastas.
* **Justificativa da decisão:** Delegar a formatação e organização visual do documento agiliza a documentação técnica mantendo o padrão de apresentação profissional, enquanto o conteúdo, os comandos reais e as decisões de arquitetura permaneceram sob meu controle e revisão.
* **Como foi validado:** Revisei os comandos para direcionar os insumos fornecidos à pasta do projeto sem alterar seus padrões originais (`python scripts/gerar_dados.py --saida data` e `python api/api_verdejar.py --dados data`), além de conferir os caminhos `database/schema.sql` e `python3 -m src.main`.

---

## Sugestões rejeitadas

### 1. Agrupamento de todos os arquivos fornecidos dentro de uma pasta única (`insumos/`)
* **O que foi proposto/sugerido:** Inicialmente, seguindo o layout sugerido no documento de referência, foi apresentada a estrutura colocando `api_verdejar.py`, `schema.sql`, `gerar_dados.py` e `data/` juntos dentro de uma pasta `insumos/`.
* **Motivo da rejeição:** Misturar um serviço HTTP executável (`api_verdejar.py`), scripts DDL de banco de dados e arquivos CSV/JSON no mesmo diretório dificulta a manutenção e foge do padrão de organização de projetos Python/Dados.
* **O que foi feito no lugar:** Reorganizei a estrutura em diretórios dedicados por responsabilidade (`api/`, `database/`, `scripts/` e `data/`) e documentei a justificativa no `README.md`.

### 2. [Preencher durante o desenvolvimento do código/SQL]
* **O que foi proposto/sugerido:** 
* **Motivo da rejeição:** 
* **O que foi feito no lugar:** 

---

## Falhas e retrabalho

### 1. [Preencher quando encontrar um bug ou ajuste necessário em código gerado pela IA]
* **Contexto e falha encontrada:** 
* **Impacto:** 
* **Retrabalho realizado e validação:**
