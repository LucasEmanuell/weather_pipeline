# 🌤️ Pipeline ETL Meteorológico & Automação de Climatização (Fortaleza-CE)

Este é um projeto ponta a ponta de Engenharia e Análise de Dados focado na cidade de Fortaleza. Ele automatiza a coleta de dados climáticos em tempo real, estrutura essas informações em um banco de dados relacional e gera insights acionáveis para automação de sistemas HVAC (Ar-condicionado e Ventilação) visando eficiência energética.

## 🎯 Contexto e Valor de Negócio
O clima impacta diretamente custos operacionais em logística, armazenamento e rotinas de escritório. Em vez de apenas armazenar a temperatura, este projeto traduz variações climáticas em regras de negócio. 
O pipeline consolida dados históricos e em tempo real para responder: **"Em qual horário o risco de alto consumo de energia elétrica com climatização atinge seu pico crítico?"**

## 🛠️ Stack Tecnológica
* **Orquestração:** Apache Airflow 3.1 (via Docker Compose)
* **Linguagem Principal:** Python 3.12+ (gerenciado via `uv`)
* **Processamento e Transformação:** Pandas
* **Armazenamento:** PostgreSQL 16
* **Data Viz & EDA:** Jupyter Notebook, Matplotlib, Seaborn
* **Fontes de Dados (APIs):** OpenWeatherMap (Tempo Real) e Open-Meteo (Carga Histórica)

## ⚙️ Arquitetura do Pipeline

O fluxo de dados é dividido em duas frentes: uma carga histórica inicial (Backfill) e um fluxo contínuo (Streaming em lotes).

1. **Backfill (`src/backfill_history.py`):** Script ad-hoc para buscar os últimos 30 dias de dados climáticos de Fortaleza (resolução horária), adequar o schema e popular o banco de dados inicial.
2. **DAG Airflow (`dags/weather_dag.py`):** Executado a cada 1 hora via TaskFlow API:
   - **Extract:** Faz a requisição à API do OpenWeatherMap e salva os dados brutos em `.json`.
   - **Transform:** Achata (*flattens*) o JSON, lida com chaves dinâmicas (ex: ausência de chuva), converte o fuso horário (UTC para `America/Fortaleza`) e salva o DataFrame processado em `.parquet` para compressão e performance.
   - **Load:** Injeta os dados estruturados no banco PostgreSQL utilizando `SQLAlchemy` e `psycopg2`.

## 📊 Casos de Uso e Análise (EDA)
O arquivo `notebooks/analysis_data.ipynb` contém a análise exploratória e a aplicação prática dos dados, incluindo:
* **Tendência Histórica:** Visualização do batimento climático (Temperatura vs. Umidade) ao longo do mês.
* **Sazonalidade Diária:** Cálculo da temperatura média por hora do dia.
* **Automação HVAC (Business Case):** Um modelo de probabilidade que categoriza a necessidade de refrigeração (Apenas Ventilação, Modo Eco, Potência Máxima) baseado na sensação térmica, identificando o período das 12h às 14h como o pico crítico de custo operacional.

---

## 🏗️ Este Projeto vs. O "Mundo Real" (Produção)
Embora funcional, a arquitetura atual foi desenhada para aprendizado e prototipação local. Em um ambiente corporativo produtivo (Cloud/Big Data), as seguintes adaptações seriam obrigatórias:

| Componente | Cenário Atual (Local) | Cenário Produtivo Real | Por que mudar? |
| :--- | :--- | :--- | :--- |
| **Armazenamento Intermediário** | Arquivos locais `.json` e `.parquet` na pasta `/data`. | **Cloud Object Storage** (Amazon S3, Google Cloud Storage, Azure Blob). | Garantir alta disponibilidade e permitir processamento distribuído (Data Lake). Servidores locais podem perder dados se o container falhar. |
| **Gerenciamento de Senhas** | Arquivos `.env` lidos pelo script Python. | **Airflow Connections / Secret Managers** (AWS Secrets, HashiCorp Vault). | Segurança corporativa. O código nunca deve enxergar senhas brutas ou tokens de API diretamente. |
| **Estratégia de Load (Idempotência)** | Inserção simples via Pandas (`if_exists='append'`). | **Operações de UPSERT (Merge/Update on Conflict)**. | Se o Airflow rodar a mesma hora duas vezes por acidente, o `append` duplica os dados. O UPSERT garante que o pipeline seja *idempotente* (pode rodar 1000 vezes e o resultado é o mesmo). |
| **Qualidade de Dados (Data Quality)** | Validação manual no script Pandas (ex: forçar criação da coluna `rain.1h`). | **Contratos de Dados** (Great Expectations, Pydantic, Soda). | Se a API mudar o formato do JSON de surpresa, o pipeline quebra. Ferramentas de DQ validam a estrutura antes de salvar no banco. |
| **Infraestrutura Airflow** | Execução Single-Node via Docker Compose. | **Kubernetes (EKS/GKE) ou Managed Services** (Cloud Composer, MWAA). | Escalabilidade. Em produção, milhares de DAGs rodam simultaneamente, exigindo escalonamento automático de *Workers* via Celery ou KubernetesExecutor. |

---

## 🚀 Como executar o projeto localmente

**1. Pré-requisitos:**
* Docker e Docker Compose nativos instalados.
* PostgreSQL rodando nativamente no host (Ubuntu/Linux).
* [uv](https://github.com/astral-sh/uv) (Package manager para Python).

**2. Configuração:**
* Clone o repositório.
* Crie o banco `weather_data` no PostgreSQL local.
* Configure o arquivo `.env` dentro da pasta `config/` contendo as variáveis: `user`, `password`, `database` e `API_KEY`.

**3. Inicialização:**
```bash
# Sincronizar pacotes Python (incluindo Jupyter e bibliotecas de DataViz)
uv sync

# Popular dados históricos (opcional)
uv run src/backfill_history.py

# Subir a infraestrutura de orquestração
docker compose up -d

```

Acesse a interface do Airflow em `http://localhost:8080`, ative a chave da DAG `weather_pipeline` e o agendador cuidará do resto.
