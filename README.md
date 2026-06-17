# NL-to-SQL Agent

> A production-grade, multi-agent system that converts natural language into validated, executable SQL — powered by vLLM, LangGraph, and Langflow.

---

## Table of Contents

- [Overview](#overview)
- [Demo](#demo)
- [Architecture](#architecture)
- [Agent Pipeline](#agent-pipeline)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Running the Server](#running-the-server)
  - [REST API](#rest-api)
  - [Langflow Integration](#langflow-integration)
- [Project Structure](#project-structure)
- [API Reference](#api-reference)
- [Security](#security)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

NL-to-SQL Agent is an agentic workflow that accepts a plain-English question about your data and returns the correct SQL query — along with the query results. The system understands intent, introspects the live database schema, generates SQL with a fine-tuned LLM, validates the output, and executes it, all without requiring users to know SQL.

It exposes a FastAPI backend that integrates natively with [Langflow](https://github.com/langflow-ai/langflow) through custom drag-and-drop components, enabling visual workflow construction for non-technical users.

---

## Demo

The screenshots below show the SQL Agent running inside a Langflow workflow, converting natural language questions into SQL and executing them against a live database via MCP.

**Aggregation query — monthly sales grouped by month:**

![Monthly sales aggregation query](assets/demo-monthly-sales.png)

**Simple retrieval — selecting all orders:**

![Select all orders query](assets/demo-select-orders.png)

**Filtered query — products with zero stock:**

![Out-of-stock products query](assets/demo-out-of-stock.png)

**REST API via PowerShell — complex JOIN query with results:**

![PowerShell API demo showing JOIN query and tabular results](assets/demo-api-powershell.png)

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Client / Langflow UI                │
│              (REST API  or  Drag-and-drop workflow)     │
└──────────────────────────┬──────────────────────────────┘
                           │  HTTP POST /query
                           ▼
┌─────────────────────────────────────────────────────────┐
│              FastAPI Server  (port 8080)                │
│              langflow_server.py                         │
└──────────────────────────┬──────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│           LangGraph Orchestrator (StateGraph)           │
│                                                         │
│  ┌──────────────┐    ┌──────────────┐                  │
│  │    Query     │───▶│    Schema    │                  │
│  │ Understanding│    │   Retrieval  │                  │
│  └──────────────┘    └──────┬───────┘                  │
│                             │                           │
│                             ▼                           │
│  ┌──────────────┐    ┌──────────────┐                  │
│  │  Validation  │◀───│     SQL      │                  │
│  │    Agent     │    │  Generation  │                  │
│  └──────┬───────┘    └──────────────┘                  │
│         │  (retry loop, max 3)                          │
│         ▼                                               │
│  ┌──────────────┐                                       │
│  │  Execution   │                                       │
│  │    Agent     │                                       │
│  └──────────────┘                                       │
└──────────────────────────┬──────────────────────────────┘
                           │
          ┌────────────────┴─────────────────┐
          ▼                                  ▼
  ┌───────────────┐                 ┌────────────────┐
  │  PostgreSQL   │                 │   MCP Server   │
  │   Database    │                 │   (SSE/HTTP)   │
  └───────────────┘                 └────────────────┘
```

---

## Agent Pipeline

Each request flows through five specialized agents coordinated by a LangGraph `StateGraph`:

| Step | Agent | Responsibility |
|------|-------|----------------|
| 1 | **Query Understanding** | Extracts intent (retrieval, aggregation, ranking, …), entities, time filters, and required tables from the natural language input |
| 2 | **Schema Agent** | Dynamically reads the live database schema and formats the relevant tables and columns for the LLM context |
| 3 | **SQL Generation** | Calls the `SQL-R1-7B` model via a vLLM endpoint; formats a structured prompt and parses the raw LLM output into clean SQL |
| 4 | **Validation Agent** | Runs multi-layer SQL checks (syntax via `sqlglot`, table existence, column existence, JOIN completeness); triggers retry on recoverable errors |
| 5 | **Execution Agent** | Executes the validated SQL against the configured database (PostgreSQL or MCP) and returns structured results |

The validation→generation loop retries up to **3 times** with targeted error feedback injected into the prompt on each pass.

---

## Features

- **No hardcoded credentials** — database configuration is passed per-request; nothing is stored in `.env` by default
- **Multi-database support** — PostgreSQL (via `psycopg2`) and MCP (Model Context Protocol) server over SSE
- **Agentic retry loop** — failed SQL is automatically regenerated with validation feedback until it passes or the retry limit is reached
- **Langflow integration** — custom `DatabaseConnection` and `SQLAgent` components for visual workflow building
- **OpenAI-compatible LLM API** — works with any vLLM-hosted model through the `/v1/completions` endpoint
- **sqlglot-powered validation** — dialect-aware SQL parsing with checks for syntax, table names, column names, and JOIN conditions
- **FastAPI + async** — fully async request handling with Pydantic v2 request/response validation
- **CORS enabled** — ready for browser-based front-ends and Langflow's built-in HTTP caller

---

## Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.10+ | |
| vLLM server | any | Must serve `SQL-R1-7B` (or compatible model) at `/v1/completions` |
| PostgreSQL | 13+ | Optional; required only for PostgreSQL backend |
| MCP server | — | Optional; required only for MCP backend |
| Langflow | 1.x | Optional; required only for visual workflow UI |

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/abhi29032004/SQL_Agent.git
cd SQL_Agent

# 2. Create and activate a virtual environment
python -m venv myenv

# Windows
myenv\Scripts\activate

# macOS / Linux
source myenv/bin/activate

# 3. Install core dependencies
pip install -r requirements.txt

# 4. (Optional) Install Langflow and its component dependencies
pip install -r requirements_langflow.txt
pip install langflow

# 5. (Optional) Copy Langflow custom components
# Windows PowerShell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.langflow\custom_components"
Copy-Item langflow_components\*.py "$env:USERPROFILE\.langflow\custom_components\"

# macOS / Linux
mkdir -p ~/.langflow/custom_components
cp langflow_components/*.py ~/.langflow/custom_components/
```

---

## Configuration

The server uses **runtime database configuration** — no `.env` file is required for database credentials. You pass them in each API request (see [API Reference](#api-reference)).

The only environment variables you may set are for the vLLM backend:

| Variable | Default | Description |
|----------|---------|-------------|
| `VLLM_BASE_URL` | `http://localhost:8000` | Base URL of your vLLM inference server |
| `VLLM_MODEL` | `MPX0222forHF/SQL-R1-7B` | Model identifier served by vLLM |

Create an optional `.env` file in the project root:

```ini
VLLM_BASE_URL=http://your-vllm-server:8000
VLLM_MODEL=MPX0222forHF/SQL-R1-7B
```

---

## Usage

### Running the Server

```bash
# Start the FastAPI server on port 8080
python langflow_server.py
```

The server starts with live-reload enabled. Visit `http://localhost:8080` to confirm it is running.

```bash
# (Optional) Start Langflow in a separate terminal
langflow run
# Langflow UI available at http://localhost:7860
```

### REST API

**Health check:**

```bash
curl http://localhost:8080/health
```

**Convert natural language to SQL and execute:**

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Show me the top 10 customers by total order value",
    "execute": true,
    "database_config": {
      "db_type": "postgresql",
      "host": "localhost",
      "port": 5432,
      "database": "mydb",
      "user": "admin",
      "password": "secret"
    }
  }'
```

**Get a formatted response (cleaner output for UI consumption):**

```bash
curl -X POST http://localhost:8080/query/formatted \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Count orders placed in the last 30 days",
    "execute": true,
    "database_config": {
      "db_type": "mcp",
      "mcp_url": "https://your-mcp-server/sse"
    }
  }'
```

**Example queries the system understands:**

```
"Show me all customers from New York"
"What are the top 10 products by revenue?"
"Count orders from last month"
"List pending orders with their customer names"
"What is the average order value by product category?"
"Find orders where total amount is greater than 500"
```

### Langflow Integration

1. Start both the FastAPI server and Langflow (see above).
2. Open `http://localhost:7860` in your browser.
3. Create a new flow and add the following custom components:
   - **Database Connection** — configure your database credentials once
   - **SQL Agent** — connects to `http://localhost:8080` and executes queries
   - **Text Input** — for entering natural language questions
   - **Text Output** — displays the results
4. Wire them: `Text Input → SQL Agent → Text Output`, with `Database Connection → SQL Agent`.

---

## Project Structure

```
SQL_Agent/
│
├── langflow_server.py              # FastAPI app — main entry point
│
├── workflow/
│   └── orchestrator.py             # LangGraph StateGraph — coordinates all agents
│
├── agents/
│   ├── query_understanding.py      # Intent extraction and entity recognition
│   ├── schema_agent.py             # Live database schema retrieval
│   ├── sql_generation_agent.py     # vLLM prompt formatting and SQL generation
│   ├── validation_agent.py         # Multi-layer SQL validation and retry logic
│   └── execution_agent.py          # SQL execution against PostgreSQL or MCP
│
├── tools/
│   ├── vllm_llm.py                 # Async vLLM HTTP client (OpenAI-compatible)
│   ├── schema_reader.py            # Database schema introspection
│   ├── sql_validator.py            # sqlglot-based SQL parser and validator
│   ├── postgresql_executor.py      # PostgreSQL query executor
│   └── mcp_executor.py             # MCP server query executor (SSE)
│
├── langflow_components/
│   ├── database_connection.py      # Langflow custom component — DB config
│   └── sql_agent.py                # Langflow custom component — SQL agent
│
├── prompts/
│   └── sql_prompt.txt              # Prompt template for SQL generation
│
├── schema/
│   └── schema.json                 # Cached/fallback database schema
│
├── requirements.txt                # Core dependencies
└── requirements_langflow.txt       # Additional dependencies for Langflow
```

---

## API Reference

### `GET /health`

Returns the current service health status.

**Response:**
```json
{
  "status": "healthy",
  "vllm_status": "available",
  "message": "Service is running - database connections are per-request"
}
```

---

### `POST /query`

Converts a natural language query to SQL and optionally executes it.

**Request body:**

```json
{
  "query": "string (required) — natural language question",
  "execute": "boolean (default: true) — whether to execute the SQL",
  "database_config": {
    "db_type": "postgresql | mcp",

    // PostgreSQL fields
    "host": "string",
    "port": "integer",
    "database": "string",
    "user": "string",
    "password": "string",

    // MCP fields
    "mcp_url": "string — SSE endpoint URL",

    // Common
    "timeout": "integer (default: 30) — query timeout in seconds"
  }
}
```

**Success response (`status: "success"`):**

```json
{
  "status": "success",
  "user_query": "Show me all customers",
  "analysis": {
    "intent": "retrieval",
    "entities": ["customers"],
    "filters": {},
    "required_tables": ["customers"]
  },
  "sql": "SELECT * FROM customers;",
  "execution_result": {
    "data": [...],
    "message": "Returned 42 rows"
  },
  "retry_count": 0
}
```

---

### `POST /query/formatted`

Same as `/query` but returns a simplified response intended for display in UI components.

**Success response:**

```json
{
  "status": "success",
  "user_query": "Show me all customers",
  "sql": "SELECT * FROM customers;",
  "execution_summary": "Returned 42 rows",
  "results": [...]
}
```

---

## Security

- **Never commit credentials.** Database passwords must be provided at request time, not stored in version control.
- **Use environment variables** for `VLLM_BASE_URL` and `VLLM_MODEL` in production deployments; inject them via your deployment platform's secret management.
- **Enable API authentication** before exposing this server over a network. FastAPI supports OAuth2, API keys, and JWT out of the box.
- **Use TLS** (`https://`) for all connections in production, including the vLLM endpoint and any MCP server URLs.
- **Restrict CORS** origins in production. The current `allow_origins=["*"]` setting is suitable for local development only. Update `CORSMiddleware` in `langflow_server.py` to allow only trusted origins.
- **Review generated SQL** before executing in production environments. The system includes a validation layer, but LLM-generated queries should be audited for sensitive operations (`DELETE`, `DROP`, `UPDATE`) before enabling execution.

---

## Contributing

Contributions are welcome. Please follow these steps:

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Commit your changes with a clear message: `git commit -m "feat: add support for MySQL backend"`
4. Push to your fork: `git push origin feature/your-feature-name`
5. Open a Pull Request describing what changed and why.

Please ensure:
- New agents or tools include docstrings.
- Dependencies are pinned in `requirements.txt`.
- No credentials or personal data are included in commits.

---

## License

```
MIT License

Copyright (c) 2025 Abhishek Jois (abhi29032004)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
