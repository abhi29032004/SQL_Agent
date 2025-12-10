# NL to SQL Agent 🤖

Production-ready agentic workflow for converting natural language queries into SQL using **MPX0222forHF/SQL-R1-7B** via vLLM.

## 🏗️ Architecture

This system uses a **multi-agent architecture** orchestrated by LangGraph:

1. **Query Understanding Agent** - Extracts intent, entities, and filters
2. **Schema Agent** - Retrieves relevant database schema
3. **SQL Generation Agent** - Generates SQL using vLLM + SQL-R1-7B
4. **Validation Agent** - Validates SQL correctness
5. **Execution Agent** - Executes SQL (mock mode)

## 📁 Project Structure

```
nl-to-sql-agent/
├── agents/                      # Agent implementations
│   ├── query_understanding.py   # Intent & entity extraction
│   ├── schema_agent.py          # Schema retrieval
│   ├── sql_generation_agent.py  # SQL generation via vLLM
│   ├── validation_agent.py      # SQL validation
│   └── execution_agent.py       # Mock execution
├── tools/                       # Utility tools
│   ├── schema_reader.py         # Schema JSON reader
│   ├── vllm_llm.py             # vLLM client
│   ├── sql_validator.py        # SQL validation (sqlglot)
│   └── mock_executor.py        # Mock SQL executor
├── workflow/                    # LangGraph orchestration
│   └── orchestrator.py         # Main workflow coordinator
├── schema/                      # Database schemas
│   └── schema.json             # Sample ecommerce schema
├── prompts/                     # Prompt templates
│   └── sql_prompt.txt          # SQL generation prompt
├── app.py                      # FastAPI application
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## 🚀 Setup

### Prerequisites

- Python 3.9+
- PostgreSQL database
- vLLM server with SQL-R1-7B model (can be hosted on cloud or locally)

### Installation

1. **Clone and navigate:**
```bash
cd SQL_Agent
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your configuration (database and vLLM endpoint)
```

### Setup vLLM Server (Cloud or Local)

#### Option 1: Host vLLM on Cloud (AWS, GCP, Azure)

**On your cloud instance:**

1. **Install vLLM:**
```bash
pip install vllm
```

2. **Start vLLM server:**
```bash
python -m vllm.entrypoints.openai.api_server \
  --model MPX0222forHF/SQL-R1-7B \
  --host 0.0.0.0 \
  --port 8000 \
  --dtype auto \
  --gpu-memory-utilization 0.9
```

3. **Configure firewall to allow port 8000:**
   - AWS: Add inbound rule in Security Group (Port 8000, TCP)
   - GCP: Add firewall rule allowing tcp:8000
   - Azure: Add inbound port rule for 8000

4. **Get your public IP:**
```bash
curl ifconfig.me
```

5. **Update `.env` file on your local machine:**
```bash
VLLM_BASE_URL=http://YOUR_PUBLIC_IP:8000
VLLM_MODEL=MPX0222forHF/SQL-R1-7B
```

6. **Test connection:**
```bash
curl http://YOUR_PUBLIC_IP:8000/health
```

#### Option 2: Run vLLM Locally

1. **Install vLLM:**
```bash
pip install vllm
```

2. **Start vLLM server (requires GPU):**
```bash
python -m vllm.entrypoints.openai.api_server \
  --model MPX0222forHF/SQL-R1-7B \
  --host 0.0.0.0 \
  --port 8000
```

3. **Keep `.env` with localhost:**
```bash
VLLM_BASE_URL=http://localhost:8000
VLLM_MODEL=MPX0222forHF/SQL-R1-7B
```

### Setup PostgreSQL Database

1. **Update `.env` with your database credentials:**
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database
DB_USER=your_user
DB_PASSWORD=your_password
```

2. **The agent will automatically read schema from your database**

### Start the Application

```bash
python app.py
```

The API will be available at `http://localhost:8080`

## 📡 API Endpoints

### POST `/query`

Convert natural language to SQL (detailed response).

**Request:**
```json
{
  "query": "Show me total sales per category in the last 30 days",
  "execute": true
}
```

**Response:**
```json
{
  "status": "success",
  "user_query": "Show me total sales per category in the last 30 days",
  "analysis": {
    "intent": "aggregation",
    "entities": ["orders", "products", "categories"],
    "filters": {"time_range": {"value": 30, "unit": "day"}},
    "required_tables": ["orders", "order_items", "products"]
  },
  "sql": "SELECT p.category, SUM(o.total_amount) as total_sales FROM orders o JOIN order_items oi ON o.order_id = oi.order_id JOIN products p ON oi.product_id = p.product_id WHERE o.order_date >= NOW() - INTERVAL '30 days' GROUP BY p.category;",
  "execution_result": {
    "success": true,
    "query_type": "SELECT",
    "execution_time_ms": 145,
    "row_count": 5,
    "data": [...]
  }
}
```

### POST `/query/formatted`

Convert natural language to SQL (clean response with just results).

**Request:**
```json
{
  "query": "Show all customers with their total orders",
  "execute": true
}
```

**Response:**
```json
{
  "status": "success",
  "user_query": "Show all customers with their total orders",
  "sql": "SELECT c.first_name, c.last_name, COUNT(o.id) AS total_orders FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id;",
  "execution_summary": "Query returned 10 row(s)",
  "results": [
    {"first_name": "John", "last_name": "Doe", "total_orders": 5},
## 🧪 Testing

### Using cURL

```bash
# Detailed response
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me top 5 customers by total orders"}'

# Clean formatted response
curl -X POST http://localhost:8080/query/formatted \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me top 5 customers by total orders"}'
```

### Using PowerShell
## 🔧 Configuration

Edit `.env` file:

```env
# vLLM Configuration (use public IP if hosted on cloud)
VLLM_BASE_URL=http://52.13.215.203:8000  # Or http://localhost:8000 for local
VLLM_MODEL=MPX0222forHF/SQL-R1-7B

# Application Configuration
APP_PORT=8080

# PostgreSQL Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database
DB_USER=your_user
DB_PASSWORD=your_password
```

**Important Notes:**
- If vLLM is on **cloud**, use the **public IP** and ensure port 8000 is open in firewall
- If vLLM is **local**, use `localhost` or `127.0.0.1`
- The agent reads schema directly from your PostgreSQL database
- All queries are executed on the real database (not mock)
Write-Host "`n💾 Generated SQL:" -ForegroundColor Cyan
Write-Host $r.sql
Write-Host "`n✅ $($r.execution_summary)" -ForegroundColor Green
Write-Host "`n📊 Results:" -ForegroundColor Cyan
$r.results | Format-Table -AutoSize
```

### Using Python

```python
import requests

response = requests.post(
    "http://localhost:8080/query/formatted",
    json={"query": "Show me total sales per category", "execute": true}
)

result = response.json()
print(f"SQL: {result['sql']}")
print(f"\nResults:")
for row in result['results']:
    print(row)
```
```env
VLLM_BASE_URL=http://localhost:8000
VLLM_MODEL=MPX0222forHF/SQL-R1-7B
APP_PORT=8080
```

## 🧪 Testing

### Using cURL

```bash
## 🛠️ Tools

- **schema_reader**: Loads schema directly from PostgreSQL database
- **vllm_llm**: Calls vLLM API for SQL generation (can be local or cloud-hosted)
- **sql_validator**: Validates SQL using sqlglot
- **db_executor**: Executes SQL on PostgreSQL database

## 📊 Schema Management

The agent automatically reads your database schema from PostgreSQL. No need to manually maintain `schema.json` - it's dynamically loaded from your database on startup.

To use a static JSON schema instead:
1. Set `USE_LIVE_SCHEMA=false` in `.env`
2. Edit `schema/schema.json` with your schema

## 🔒 Production Notes

- **Database connection**: Currently connects to real PostgreSQL - use with caution
- Add **authentication/authorization** before deploying
- Implement **rate limiting** to prevent abuse
- Add **request logging and monitoring**
- Set up **error tracking** (e.g., Sentry)
- Use **environment-specific configs** for dev/staging/prod
- Consider **read-only database user** for SELECT-only queries
- Add **query approval workflow** for destructive operations (DELETE, DROP)

## ⚠️ Security Considerations

**Cloud vLLM Setup:**
- Use VPC/private networking when possible
- Restrict port 8000 to specific IP addresses
- Consider using HTTPS with proper SSL certificates
- Implement API authentication tokens

**Database Security:**
- Use connection pooling
- Enable SSL for database connections
- Use least-privilege database user
- Sanitize all SQL (validation agent helps with this)
- Log all destructive operations
```
User Query
    ↓
Query Understanding Agent
    ↓
Schema Agent
    ↓
SQL Generation Agent (vLLM)
    ↓
Validation Agent
    ↓ (retry if invalid)
    ↓
Execution Agent (Mock)
    ↓
Response to User
```

## 🛠️ Tools

- **schema_reader**: Loads and formats database schema
- **vllm_llm**: Calls vLLM API for SQL generation
- **sql_validator**: Validates SQL using sqlglot
- **mock_executor**: Simulates SQL execution

## 📊 Schema Management

Add your database schema in `schema/schema.json`:

```json
{
  "database": "your_db",
  "tables": [...],
  "relationships": [...]
}
```

## 🔒 Production Notes

- Replace mock executor with real database connection
- Add authentication/authorization
- Implement rate limiting
- Add request logging and monitoring
- Set up error tracking (e.g., Sentry)
- Use environment-specific configs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📝 License

MIT License

## 🐛 Troubleshooting

**vLLM Connection Error:**
- Ensure vLLM server is running on port 8000
- Check `VLLM_BASE_URL` in `.env`

**SQL Validation Errors:**
- Review schema.json for correct table/column names
- Check SQL-R1-7B model output format

**Import Errors:**
- Verify all dependencies installed: `pip install -r requirements.txt`

## 📧 Support

For issues and questions, please open a GitHub issue.
