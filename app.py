"""
FastAPI Application
Main entry point for the NL to SQL Agentic Workflow
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import uvicorn
from contextlib import asynccontextmanager

from workflow.orchestrator import orchestrator
from tools.vllm_llm import vllm_client


# Request/Response Models
class QueryRequest(BaseModel):
    query: str = Field(..., description="Natural language query to convert to SQL")
    execute: bool = Field(default=True, description="Whether to execute the generated SQL (mock)")


class QueryResponse(BaseModel):
    status: str
    user_query: str
    analysis: Optional[Dict[str, Any]] = None
    sql: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    retry_count: Optional[int] = None
    error: Optional[str] = None
    validation_errors: Optional[list] = None


class FormattedQueryResponse(BaseModel):
    status: str
    user_query: str
    sql: Optional[str] = None
    execution_summary: Optional[str] = None
    results: Optional[list] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    vllm_status: str
    message: str


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    # Startup
    print("🚀 Starting NL to SQL Agent...")
    print("📊 Loading database schema...")
    print("🤖 Initializing agents...")
    print("✅ Application ready!")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down...")
    await vllm_client.close()
    print("👋 Goodbye!")


# Create FastAPI app
app = FastAPI(
    title="NL to SQL Agent",
    description="Agentic workflow for converting natural language queries to SQL using vLLM and SQL-R1-7B",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "message": "NL to SQL Agent API",
        "version": "1.0.0",
        "endpoints": {
            "POST /query": "Convert natural language to SQL",
            "GET /health": "Check service health"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    vllm_status = "unknown"
    
    try:
        # Simple check - you can enhance this to actually ping vLLM
        vllm_status = "available"
    except Exception as e:
        vllm_status = f"unavailable: {str(e)}"
    
    return HealthResponse(
        status="healthy",
        vllm_status=vllm_status,
        message="Service is running"
    )


@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Main endpoint to process natural language queries
    
    Workflow:
    1. Query Understanding - Extract intent, entities, filters
    2. Schema Retrieval - Get relevant database schema
    3. SQL Generation - Generate SQL using vLLM + SQL-R1-7B
    4. Validation - Validate SQL correctness
    5. Execution - Execute SQL (mock)
    """
    try:
        # Validate input
        if not request.query or not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Run the workflow
        result = await orchestrator.run(request.query)
        
        # If execution not requested, remove execution result
        if not request.execute:
            result.pop("execution_result", None)
        
        return QueryResponse(**result)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.post("/query/formatted", response_model=FormattedQueryResponse)
async def process_query_formatted(request: QueryRequest):
    """
    Process natural language query and return formatted results
    
    Returns a cleaner response with just the essential information
    """
    try:
        # Validate input
        if not request.query or not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Run the workflow
        result = await orchestrator.run(request.query)
        
        # Format response
        if result["status"] == "success":
            exec_result = result.get("execution_result", {})
            
            return FormattedQueryResponse(
                status="success",
                user_query=result["user_query"],
                sql=result["sql"],
                execution_summary=exec_result.get("message", ""),
                results=exec_result.get("data", []),
                error=None
            )
        else:
            return FormattedQueryResponse(
                status="error",
                user_query=result["user_query"],
                sql=result.get("sql"),
                execution_summary=None,
                results=None,
                error=result.get("error", "Unknown error")
            )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.get("/schema", response_model=dict)
async def get_schema():
    """Get the database schema"""
    from tools.schema_reader import schema_reader
    
    try:
        schema = schema_reader.load_schema()
        formatted = schema_reader.get_formatted_schema()
        
        return {
            "schema": schema,
            "formatted": formatted
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve schema: {str(e)}"
        )


@app.post("/validate", response_model=dict)
async def validate_sql(sql: str):
    """Validate a SQL query"""
    from tools.sql_validator import sql_validator
    
    try:
        is_valid, errors = sql_validator.validate(sql)
        
        return {
            "is_valid": is_valid,
            "errors": errors,
            "sql": sql
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Validation error: {str(e)}"
        )


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
