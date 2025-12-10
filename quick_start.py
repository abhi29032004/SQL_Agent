"""
Quick Start Guide - Run the NL to SQL Agent
"""

# STEP 1: Start vLLM Server (in a separate terminal)
# ==================================================
# python -m vllm.entrypoints.openai.api_server \
#   --model MPX0222forHF/SQL-R1-7B \
#   --host 0.0.0.0 \
#   --port 8000


# STEP 2: Start the FastAPI application
# ======================================
# python app.py


# STEP 3: Send queries using curl or Python
# ==========================================

# Option A: Using curl
# --------------------
"""
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me total sales per category in the last 30 days"}'
"""

# Option B: Using Python requests
# --------------------------------
import requests

def query_nl_to_sql(natural_language_query: str):
    """Send a natural language query to the agent"""
    response = requests.post(
        "http://localhost:8080/query",
        json={
            "query": natural_language_query,
            "execute": True  # Set to False if you don't want mock execution
        }
    )
    return response.json()


# Example queries to try:
if __name__ == "__main__":
    queries = [
        "Show me total sales per category in the last 30 days",
        "List top 5 customers by total orders",
        "Get average order value for each customer",
        "Find products with stock less than 10",
        "Show all completed orders from yesterday"
    ]
    
    print("🤖 NL to SQL Agent - Quick Test\n")
    
    for query in queries:
        print(f"\n📝 Query: {query}")
        print("-" * 60)
        
        try:
            result = query_nl_to_sql(query)
            
            if result["status"] == "success":
                print(f"✅ Generated SQL:")
                print(f"{result['sql']}\n")
            else:
                print(f"❌ Error: {result.get('error')}")
        
        except Exception as e:
            print(f"❌ Connection Error: {e}")
            print("Make sure the API is running on http://localhost:8080")
            break
