"""
SQL Execution Agent
Executes SQL queries on PostgreSQL database
"""
from typing import Dict, Any
from tools.mock_executor import db_executor


class ExecutionAgent:
    def __init__(self):
        self.db_executor = db_executor
    
    def execute(self, sql: str) -> Dict[str, Any]:
        """
        Execute SQL query on database
        
        Args:
            sql: SQL query to execute
            
        Returns:
            Execution results
        """
        try:
            result = self.db_executor.execute(sql)
            
            if result.get("status") == "error":
                return {
                    "status": "error",
                    "sql": sql,
                    "error": result.get("error"),
                    "message": result.get("message")
                }
            
            return {
                "status": "success",
                "sql": sql,
                "result": result,
                "message": "Query executed successfully"
            }
        except Exception as e:
            return {
                "status": "error",
                "sql": sql,
                "error": str(e),
                "message": f"Execution failed: {str(e)}"
            }
    
    def format_result(self, execution_result: Dict[str, Any]) -> str:
        """
        Format execution result for display
        
        Args:
            execution_result: Result from execute()
            
        Returns:
            Formatted string representation
        """
        if execution_result["status"] == "error":
            return f"Error: {execution_result['message']}"
        
        result = execution_result["result"]
        
        output = f"Execution Time: {result['execution_time_ms']}ms\n"
        output += f"Query Type: {result['query_type']}\n"
        
        if result['query_type'] == 'SELECT':
            output += f"Rows Returned: {result['row_count']}\n"
            if result['rows']:
                output += "\nResults:\n"
                for i, row in enumerate(result['rows'], 1):
                    output += f"  Row {i}: {row}\n"
            else:
                output += "\nNo rows returned.\n"
        else:
            output += f"Rows Affected: {result['rows_affected']}\n"
        
        output += f"\n{result['message']}"
        return output
    
    def format_result_json(self, execution_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format execution result as structured JSON
        
        Args:
            execution_result: Result from execute()
            
        Returns:
            Formatted dictionary with clear structure
        """
        if execution_result["status"] == "error":
            return {
                "success": False,
                "error": execution_result.get("error"),
                "message": execution_result.get("message")
            }
        
        result = execution_result["result"]
        
        formatted = {
            "success": True,
            "query_type": result['query_type'],
            "execution_time_ms": result['execution_time_ms'],
        }
        
        if result['query_type'] == 'SELECT':
            formatted["row_count"] = result['row_count']
            formatted["data"] = result['rows']
            if result['row_count'] == 0:
                formatted["message"] = "Query executed successfully but returned no rows"
            else:
                formatted["message"] = f"Query returned {result['row_count']} row(s)"
        else:
            formatted["rows_affected"] = result['rows_affected']
            formatted["message"] = f"Query executed successfully, {result['rows_affected']} row(s) affected"
        
        return formatted


# Singleton instance
execution_agent = ExecutionAgent()
