"""
SQL Validation Agent
Validates generated SQL queries before execution
"""
from typing import Dict, Any, List
from tools.sql_validator import sql_validator


class ValidationAgent:
    def __init__(self, max_retries: int = 3):
        self.sql_validator = sql_validator
        self.max_retries = max_retries
    
    def validate(self, sql: str) -> Dict[str, Any]:
        """
        Validate SQL query
        
        Args:
            sql: SQL query to validate
            
        Returns:
            Dictionary with validation results
        """
        is_valid, errors = self.sql_validator.validate(sql)
        
        if is_valid:
            return {
                "is_valid": True,
                "errors": [],
                "sql": sql,
                "message": "SQL query is valid"
            }
        else:
            return {
                "is_valid": False,
                "errors": errors,
                "sql": sql,
                "message": f"SQL validation failed with {len(errors)} error(s)"
            }
    
    def should_regenerate(self, validation_result: Dict[str, Any], retry_count: int) -> bool:
        """
        Determine if SQL should be regenerated
        
        Args:
            validation_result: Result from validate()
            retry_count: Current retry count
            
        Returns:
            True if should regenerate, False otherwise
        """
        if validation_result["is_valid"]:
            return False
        
        if retry_count >= self.max_retries:
            return False
        
        # Check if errors are recoverable
        errors = validation_result["errors"]
        recoverable_keywords = [
            "does not exist",
            "missing",
            "ambiguous",
            "invalid"
        ]
        
        for error in errors:
            error_lower = error.lower()
            if any(keyword in error_lower for keyword in recoverable_keywords):
                return True
        
        return False
    
    def get_error_feedback(self, validation_result: Dict[str, Any]) -> str:
        """
        Generate feedback message for SQL regeneration
        
        Args:
            validation_result: Result from validate()
            
        Returns:
            Feedback string to append to regeneration prompt
        """
        if validation_result["is_valid"]:
            return ""
        
        errors = validation_result["errors"]
        feedback = "\n\nPrevious SQL had the following errors:\n"
        for i, error in enumerate(errors, 1):
            feedback += f"{i}. {error}\n"
        
        feedback += "\nPlease fix these errors and regenerate the SQL query."
        return feedback


# Singleton instance
validation_agent = ValidationAgent()
