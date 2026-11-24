# Entrega do Desafio Final — ETL da Verdejar

**Programa:** Fellowship AI-Driven Data Engineering  
**Fellow:** Everton Desiderio Ribeiro  
**Data:** 23/11/2026  

---

## 1. Link do Pull Request

* **Pull Request (aberto):** [PR #1 — Pipeline ETL Verdejar, Testes, CI e Relatório de Qualidade](https://github.com/EvertonDR/etl-verdejar-air-fellowship/pull/1)
* **URL direta:** `https://github.com/EvertonDR/etl-verdejar-air-fellowship/pull/1`

---

## 2. Link Público do Vídeo da Defesa Oral

* **Link Principal (YouTube):** [Defesa Oral — ETL da Verdejar](https://youtu.be/b9m9FTmtcY8)  
  *URL:* `https://youtu.be/b9m9FTmtcY8`
* **Link Alternativo (Google Drive):** [Defesa Oral — Cópia no Google Drive](https://drive.google.com/file/d/15AuKLfLuCw33z4teA-DUJZknG2jDAhHD/view?usp=sharing)  
  *URL:* `https://drive.google.com/file/d/15AuKLfLuCw33z4teA-DUJZknG2jDAhHD/view?usp=sharing`

---

## 3. Registro de Uso de IA

*(Cópia integral do arquivo `COMO_USEI_IA.md` conforme exigido na Seção 8 do regulamento)*

# Como Usei IA — Registro de Delegação e Validação

* **Ferramentas utilizadas:** Gemini (estruturação inicial e formatação de textos) e Copilot SDK no VS Code (configuração, extração e apoio técnico pontual).

---

## Uso das ferramentas com escopo definido

Usei as ferramentas de IA em tarefas específicas, com escopo definido por mim, e revisei as sugestões antes de aceitá-las.

### Copilot SDK no VS Code
Usei o Copilot como apoio técnico pontual em dúvidas e ajustes sobre testes, dependências e documentação. Eu defini o que precisava e revisei as orientações e alterações.

### Gemini
Usei o Gemini como apoio na revisão, organização e formatação dos documentos de texto do projeto, como o `README.md`, o `CONTRATO_DE_DADOS.md` e este registro, aplicando boas práticas para facilitar a leitura e o entendimento.

---

## Sugestões aceitas

### Consultas SQL analíticas e validação da prova de soma
* **Papel da IA nesta etapa:** Tutora (apoio conceitual e metodológico).
* **O que foi pedido:** Solicitei apoio para modelar as consultas analíticas SQL no PostgreSQL para responder às análises de negócio da Verdejar (vendas agregadas por mês, volume de pedidos por estado e identificação de pedidos com divergência de valores) e para criar uma consulta de validação matemática que comprovasse que a soma dos meses bate exatamente com a soma geral da tabela.
* **Trecho/Decisão aceita:**
  - Uso de `DATE_TRUNC('month', data_pedido)` combinado com `TO_CHAR(..., 'YYYY-MM')` para truncamento temporal e agrupamento cronológico mensal no PostgreSQL.
  - Estruturação da consulta de prova de soma utilizando *Common Table Expressions* (CTEs: `WITH vendas_mensais AS (...)`), permitindo confrontar em uma única tupla o somatório das vendas mensais contra o total geral da tabela e retornar a validação booleana (`soma_confere = t` e `diferenca = 0.00`).
* **Justificativa da decisão:** Utilizar a IA no papel de tutora permitiu aprofundar meu domínio sobre funções de agregação, agrupamentos temporais, integridade referencial em `JOIN` e técnicas analíticas de reconciliação de dados em SQL, assegurando que as análises de negócio reflitam com fidelidade os dados carregados pelo pipeline.
* **Como foi validado:** As consultas foram salvas em `database/consultas_validacao.sql` e executadas no PostgreSQL contra a base populada, confirmando os 10 meses de vendas (totalizando R$ 311.228,75), a distribuição entre os 5 estados (totalizando 5.000 pedidos), os 238 pedidos divergentes identificados e a confirmação exata da prova da soma. A lógica da prova também foi automatizada no teste `test_soma_vendas_mensais_igual_total_geral()` em `tests/test_reconciliacao.py`.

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

### Relatório de qualidade cumulativo em CSV
* **O que foi pedido:** Solicitei uma função para registrar as métricas de qualidade geradas na transformação em um arquivo CSV cumulativo (`relatorio_qualidade.csv`), adicionando um registro com timestamp a cada execução sem sobrescrever o histórico anterior.
* **Trecho/Decisão aceita:** Criação de `salvar_relatorio_qualidade` em `src/carga.py` e sua integração ao encerramento do pipeline em `src/main.py`. A função grava `data_hora`, `emails_nulos`, `estados_padronizados`, `datas_convertidas`, `valores_convertidos`, `repetidos_descartados` e `pedidos_divergentes`.
* **Justificativa da decisão:** Manter um log estruturado em CSV viabiliza a auditoria e o monitoramento da consistência dos dados ao longo do tempo, complementando a exibição em tela com um artefato persistente de observabilidade.
* **Como foi validado:** Criei o teste unitário `test_salvar_relatorio_qualidade_cria_e_anexa_linhas` em `tests/test_carga.py` usando `tmp_path`, verificando a criação do cabeçalho na primeira execução e a anexação de linhas subsequentes com sucesso.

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

### 3. Revisão e padronização profissional do `README.md`
* **O que foi pedido:** Solicitei à IA conferir e formatar o `README.md` com boas práticas de Markdown, deixando a documentação clara, organizada e profissional.
* **Trecho/Decisão aceita:** Utilizei a IA para revisar a estrutura das seções, padronizar títulos, blocos de código, instruções de instalação e execução e organizar as evidências reais em texto puro.
* **Justificativa da decisão:** A IA foi usada como apoio de revisão técnica e apresentação, preservando como base os dados reais de execução do projeto. Não foram inventados resultados nem incluídas credenciais.
* **Como foi validado:** Confirmei manualmente os comandos PowerShell, o número de testes, os contadores do ETL e os resultados das consultas antes de aceitar o conteúdo. Também corrigi o comando de aplicação do `schema.sql` para uma única linha válida no PowerShell e citei `CONTRATO_DE_DADOS.md` e `COMO_USEI_IA.md` no README.

### 4. Revisão e padronização profissional do próprio `COMO_USEI_IA.md`
* **O que foi pedido:** Solicitei à IA conferir e formatar este arquivo `COMO_USEI_IA.md` com boas práticas de Markdown, deixando o registro claro, organizado e profissional.
* **Trecho/Decisão aceita:** Utilizei a IA para revisar a estrutura das seções, padronizar a apresentação das sugestões aceitas, sugestões rejeitadas e falhas/retrabalhos, e manter uma descrição direta das validações realizadas.
* **Justificativa da decisão:** A IA foi usada apenas como apoio de revisão técnica e organização documental. Mantive sob meu controle o conteúdo técnico, as decisões do projeto e as evidências reais registradas.
* **Como foi validado:** Revisei manualmente as entradas deste arquivo, removendo informações de senhas e preservando apenas decisões, falhas, retrabalhos e resultados efetivamente verificados no projeto.

---

## Sugestões rejeitadas

### 1. Agrupamento de todos os arquivos fornecidos dentro de uma pasta única (`insumos/`)
* **O que foi proposto/sugerido:** Inicialmente, seguindo o layout sugerido no documento de referência, foi apresentada a estrutura colocando `api_verdejar.py`, `schema.sql`, `gerar_dados.py` e `data/` juntos dentro de uma pasta `insumos/`.
* **Motivo da rejeição:** Misturar um serviço HTTP executável (`api_verdejar.py`), scripts DDL de banco de dados e arquivos CSV/JSON no mesmo diretório dificulta a manutenção e foge do padrão de organização de projetos Python/Dados.
* **O que foi feito no lugar:** Reorganizei a estrutura em diretórios dedicados por responsabilidade (`api/`, `database/`, `scripts/` e `data/`) e documentei a justificativa no `README.md`.

### 2. Colocar toda a lógica de transformação e carga dentro de `src/main.py`
* **O que foi proposto/sugerido:** A IA sugeriu concentrar extração, transformação, carga e reconciliação em um único bloco do orquestrador.
* **Motivo da rejeição:** Isso elimina a separação de responsabilidades, dificulta testes isolados e permite que alterações no banco afetem diretamente as funções puras de transformação.
* **O que foi feito no lugar:** Mantive `extracao.py`, `transformacao.py` e `carga.py` como módulos separados e usei `main.py` apenas para orquestrar a execução completa.

### 3. Inserir os dados sem validar a estrutura das tuplas
* **O que foi proposto/sugerido:** A IA sugeriu usar tuplas incompletas para produtos, clientes e pedidos sem considerar todos os campos obrigatórios definidos no esquema SQL.
* **Motivo da rejeição:** A carga poderia falhar por nome de coluna incorreto ou violação de `NOT NULL`, especialmente em `cidade`, `cadastro_em` e `status`.
* **O que foi feito no lugar:** Ajustei as tuplas e os `INSERT` aos campos reais do contrato: `produto_id`, `cidade`, `cadastro_em` e `status`.

---

## Falhas e retrabalho

### 1. Implementação incorreta do arquivo de transformação
* **Contexto e falha encontrada:** A IA substituiu o conteúdo correto das funções de transformação por uma cópia incorreta do orquestrador. O arquivo passou a importar `src.transformacao` e suas próprias funções, criando um ciclo de importação. Além disso, os blocos de orquestração e carga foram colocados no módulo errado.
* **Impacto:** Os testes não eram coletados pelo `pytest`, pois ocorria `ImportError: cannot import name ... from partially initialized module`. O fluxo não podia executar `transformar_clientes`, `transformar_pedidos` ou `processar_itens_e_divergencia`.
* **Retrabalho realizado e validação:** Restaurei em `src/transformacao.py` as funções puras isoladas; removi o import circular, o uso de rede e o acesso ao banco desse módulo; mantive A1, A2, A3, A4, A5 e A6. A correção foi validada pela suíte completa de `pytest`: 12 testes aprovados.

### 2. Main responsável apenas pela extração
* **Contexto e falha encontrada:** A IA havia deixado `src/main.py` apenas extraindo clientes e pedidos e lendo o CSV. Ele não chamava transformação, carga, reconciliação ou impressão do resumo.
* **Impacto:** Mesmo o terminal mostrando 1.000 clientes e 5.100 pedidos em memória, o PostgreSQL permanecia vazio. As consultas analíticas retornavam `(0 rows)` em todas as tabelas alimentadas pelo pedido.
* **Retrabalho realizado e validação:** Integrei no `main.py` o fluxo completo: extração, transformação, construção das tuplas, carga idempotente, reconciliação e resumo. Também alinhei as instruções SQL aos nomes reais do contrato PostgreSQL: `produto_id`, `cidade`, `cadastro_em` e `status`.

### 3. Divergência entre tuplas de carga e esquema PostgreSQL
* **Contexto e falha encontrada:** A IA informou inicialmente tuplas com menos campos do que o esquema exige: clientes sem `cidade` e `cadastro_em`, pedidos sem `status` e produtos usando `id` em vez de `produto_id`.
* **Impacto:** Uma execução integrada poderia falhar em `NOT NULL`, em nomes de coluna ou ao inserir os registros em tabelas dependentes.
* **Retrabalho realizado e validação:** Corrigi os `INSERT` em `src/carga.py` e a construção das tuplas em `src/main.py` para corresponder exatamente ao `database/schema.sql`. Validação final deve incluir contagens maiores que zero no PostgreSQL e execução bem-sucedida do fluxo principal.

### 4. Falha de autenticação externa no PostgreSQL
* **Contexto e falha encontrada:** Ao executar o fluxo integrado pela porta `5432`, `psycopg` recebeu a senha correta do `.env`, mas o servidor PostgreSQL retornado pelo proxy do Docker retornou `password authentication failed for user "postgres"`.
* **Impacto:** A validação ponta a ponta foi interrompida antes da carga na primeira tentativa.
* **Retrabalho realizado e validação:** Recriei o contêiner na porta alternativa `5433`, mantendo o mesmo volume persistente dos dados. Ajustei `.env` e `.env_example` para `DB_PORT=5433`. O teste direto com `psycopg` passou e a execução completa carregou 1.000 clientes, 12 produtos, 5.000 pedidos e 12.455 itens. Executei o mesmo fluxo duas vezes consecutivas e obtive exatamente os mesmos contadores e soma reconciliada `311228.75`.

### 5. Conexão fechada durante a reconciliação
* **Contexto e falha encontrada:** A implementação de carga usa `with conn:` em `psycopg` v3 e, ao sair desse contexto, a conexão foi encerrada. Em seguida, `reconciliar_carga` tentou abrir um cursor na conexão fechada.
* **Impacto:** Os dados eram carregados, mas o fluxo falhava imediatamente após a carga sem produzir reconciliação e resumo.
* **Retrabalho realizado e validação:** O `main.py` passou a abrir uma nova conexão após `carregar_dados_idempotente()` e antes de `reconciliar_carga()`. A execução completa passou nas duas execuções consecutivas e confirmou soma destino igual à origem.

---

## 4. Reflexão por Escrito

A decisão mais desafiadora do projeto foi estruturar a reconciliação financeira com tolerância a um centavo somada à garantia de idempotência transacional. Lidar com as armadilhas de qualidade A4 (valores monetários em strings com vírgula e prefixos) e A6 (cálculo de divergência entre a soma dos itens e o valor total) exigiu abandonar tipos binários de ponto flutuante em favor de aritmética exata com `Decimal` e arredondamento `ROUND_HALF_UP` nas funções puras. Isso evitou discrepâncias infinitesimais que poderiam quebrar a reconciliação da base de 5.000 pedidos e R$ 311.228,75 no PostgreSQL. Na idempotência, optei por uma estratégia atômica de limpeza na ordem inversa das chaves estrangeiras (`itens_pedido` -> `pedidos` -> `clientes` -> `produtos`) seguida de recarga completa em transação única, assegurando estado determinístico mesmo em falhas.

Deleguei à IA tarefas operacionais bem delimitadas: scaffolding de diretórios, formatação de documentação, apoio como tutora conceitual para o truncamento mensal com `DATE_TRUNC` e a CTE da prova de soma em SQL, além do esqueleto da persistência cumulativa do relatório de qualidade. Por outro lado, fiz questão de desenvolver e validar manualmente as regras de negócio de cada armadilha, a integridade referencial estrita no schema, a depuração de problemas reais de ambiente (como o isolamento da porta 5433 no container e a correção de ciclo de imports) e a elaboração completa dos testes automatizados com `pytest`.

Se tivesse mais uma semana de desenvolvimento, minha prioridade seria implementar a orquestração local com Docker Compose, que era um dos itens opcionais do desafio. Criaria um arquivo `docker-compose.yml` capaz de subir a API local, o banco PostgreSQL e disparar a execução do ETL com um único comando, facilitando a inicialização de todo o ambiente. Além disso, implementaria a carga incremental aceitando um parâmetro de data para carregar apenas os novos pedidos a partir daquele dia mantendo a idempotência, e adicionaria mais testes para simular eventuais falhas e quedas de conexão da API.
