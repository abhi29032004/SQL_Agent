"""
Workflow Orchestrator using LangGraph
Coordinates the multi-agent workflow for NL to SQL conversion
"""
from typing import TypedDict, Annotated, Sequence
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
import operator

from agents.query_understanding import query_understanding_agent
from agents.schema_agent import schema_agent
from agents.sql_generation_agent import sql_generation_agent
from agents.validation_agent import validation_agent
from agents.execution_agent import execution_agent


# Define the state structure for the workflow
class WorkflowState(TypedDict):
    """State passed between nodes in the workflow"""
    # Input
    user_query: str
    
    # Query Understanding outputs
    intent: str
    entities: list
    filters: dict
    required_tables: list
    
    # Schema outputs
    schema: str
    schema_info: dict
    
    # SQL Generation outputs
    sql: str
    generation_prompt: str
    raw_llm_output: str
    
    # Validation outputs
    is_valid: bool
    validation_errors: list
    retry_count: int
    
    # Execution outputs
    execution_result: dict
    
    # Messages for tracking
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # Overall status
    status: str
    error: str


class SQLWorkflowOrchestrator:
    def __init__(self):
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("query_understanding", self._query_understanding_node)
        workflow.add_node("schema_retrieval", self._schema_retrieval_node)
        workflow.add_node("sql_generation", self._sql_generation_node)
        workflow.add_node("validation", self._validation_node)
        workflow.add_node("execution", self._execution_node)
        
        # Define edges
        workflow.set_entry_point("query_understanding")
        
        workflow.add_edge("query_understanding", "schema_retrieval")
        workflow.add_edge("schema_retrieval", "sql_generation")
        workflow.add_edge("sql_generation", "validation")
        
        # Conditional edge: regenerate if invalid, otherwise execute
        workflow.add_conditional_edges(
            "validation",
            self._should_regenerate,
            {
                "regenerate": "sql_generation",
                "execute": "execution",
                "fail": END
            }
        )
        
        workflow.add_edge("execution", END)
        
        return workflow.compile()
    
    async def _query_understanding_node(self, state: WorkflowState) -> WorkflowState:
        """Node 1: Query Understanding"""
        result = query_understanding_agent.understand(state["user_query"])
        
        return {
            **state,
            "intent": result["intent"],
            "entities": result["entities"],
            "filters": result["filters"],
            "required_tables": result["required_tables"],
            "messages": [HumanMessage(content=f"Understanding query: {state['user_query']}")],
            "retry_count": state.get("retry_count", 0)
        }
    
    async def _schema_retrieval_node(self, state: WorkflowState) -> WorkflowState:
        """Node 2: Schema Retrieval"""
        schema_info = schema_agent.retrieve_schema(state["required_tables"])
        
        return {
            **state,
            "schema": schema_info["formatted"],
            "schema_info": schema_info,
            "messages": [AIMessage(content="Retrieved database schema")]
        }
    
    async def _sql_generation_node(self, state: WorkflowState) -> WorkflowState:
        """Node 3: SQL Generation"""
        # Add validation feedback if regenerating
        feedback = ""
        if state.get("retry_count", 0) > 0 and not state.get("is_valid", True):
            feedback = validation_agent.get_error_feedback({
                "is_valid": False,
                "errors": state.get("validation_errors", [])
            })
        
        # Append feedback to schema if regenerating
        schema = state["schema"]
        if feedback:
            schema += feedback
        
        result = await sql_generation_agent.generate_sql(
            intent=state["intent"],
            entities=state["entities"],
            filters=state["filters"],
            required_tables=state["required_tables"],
            schema=schema,
            original_query=state["user_query"]  # Pass the original query
        )
        
        if result["status"] == "error":
            return {
                **state,
                "status": "error",
                "error": result.get("error", "SQL generation failed"),
                "messages": [AIMessage(content=f"SQL generation failed: {result.get('error')}")]
            }
        
        return {
            **state,
            "sql": result["sql"],
            "generation_prompt": result["prompt"],
            "raw_llm_output": result["raw_output"],
            "messages": [AIMessage(content="Generated SQL query")]
        }
    
    async def _validation_node(self, state: WorkflowState) -> WorkflowState:
        """Node 4: Validation"""
        # Skip validation if there was an error in generation
        if state.get("status") == "error":
            return {
                **state,
                "is_valid": False
            }
        
        validation_result = validation_agent.validate(state["sql"])
        
        return {
            **state,
            "is_valid": validation_result["is_valid"],
            "validation_errors": validation_result["errors"],
            "messages": [AIMessage(content=f"Validation: {'passed' if validation_result['is_valid'] else 'failed'}")]
        }
    
    async def _execution_node(self, state: WorkflowState) -> WorkflowState:
        """Node 5: Execution (Mock)"""
        execution_result = execution_agent.execute(state["sql"])
        
        # Format the result for better display
        formatted_result = execution_agent.format_result_json(execution_result)
        
        return {
            **state,
            "execution_result": formatted_result,
            "status": "success",
            "messages": [AIMessage(content="Executed SQL query")]
        }
    
    def _should_regenerate(self, state: WorkflowState) -> str:
        """Determine next step after validation"""
        # If error in generation, fail
        if state.get("status") == "error":
            return "fail"
        
        # If valid, proceed to execution
        if state.get("is_valid", False):
            return "execute"
        
        # Check if should regenerate
        retry_count = state.get("retry_count", 0)
        validation_result = {
            "is_valid": state.get("is_valid", False),
            "errors": state.get("validation_errors", [])
        }
        
        if validation_agent.should_regenerate(validation_result, retry_count):
            # Increment retry count
            state["retry_count"] = retry_count + 1
            return "regenerate"
        else:
            # Max retries reached or unrecoverable error
            return "fail"
    
    async def run(self, user_query: str) -> dict:
        """
        Run the complete workflow
        
        Args:
            user_query: Natural language query from user
            
        Returns:
            Final workflow state with results
        """
        initial_state = {
            "user_query": user_query,
            "messages": [],
            "retry_count": 0,
            "status": "running"
        }
        
        # Run the graph
        final_state = await self.graph.ainvoke(initial_state)
        
        # Format the response
        response = self._format_response(final_state)
        return response
    
    def _format_response(self, state: WorkflowState) -> dict:
        """Format the final workflow state into a clean response"""
        if state.get("status") == "error":
            return {
                "status": "error",
                "error": state.get("error", "Unknown error"),
                "user_query": state["user_query"]
            }
        
        if not state.get("is_valid", False):
            return {
                "status": "failed",
                "error": "SQL validation failed after maximum retries",
                "validation_errors": state.get("validation_errors", []),
                "user_query": state["user_query"],
                "sql": state.get("sql", None)
            }
        
        return {
            "status": "success",
            "user_query": state["user_query"],
            "analysis": {
                "intent": state["intent"],
                "entities": state["entities"],
                "filters": state["filters"],
                "required_tables": state["required_tables"]
            },
            "sql": state["sql"],
            "execution_result": state.get("execution_result", {}),
            "retry_count": state.get("retry_count", 0)
        }


# Singleton instance
orchestrator = SQLWorkflowOrchestrator()
