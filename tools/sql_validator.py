"""
SQL Validator Tool
Validates SQL queries for syntax errors, missing JOINs, and hallucinated columns
"""
import sqlglot
from typing import Dict, List, Any, Tuple
from tools.schema_reader import schema_reader


class SQLValidator:
    def __init__(self):
        self.schema_reader = schema_reader
    
    def validate(self, sql: str) -> Tuple[bool, List[str]]:
        """
        Validate SQL query
        
        Args:
            sql: SQL query to validate
            
        Returns:
            (is_valid, list_of_errors)
        """
        errors = []
        
        # Check 1: Syntax validation
        syntax_errors = self._check_syntax(sql)
        if syntax_errors:
            errors.extend(syntax_errors)
        
        # Check 2: Table existence
        table_errors = self._check_tables(sql)
        if table_errors:
            errors.extend(table_errors)
        
        # Check 3: Column existence
        column_errors = self._check_columns(sql)
        if column_errors:
            errors.extend(column_errors)
        
        # Check 4: JOIN conditions
        join_errors = self._check_joins(sql)
        if join_errors:
            errors.extend(join_errors)
        
        is_valid = len(errors) == 0
        return is_valid, errors
    
    def _check_syntax(self, sql: str) -> List[str]:
        """Check SQL syntax using sqlglot"""
        errors = []
        try:
            # Try to parse with multiple dialects
            parsed = sqlglot.parse_one(sql, read='postgres')
            if parsed is None:
                errors.append("Failed to parse SQL query")
        except Exception as e:
            errors.append(f"Syntax error: {str(e)}")
        return errors
    
    def _check_tables(self, sql: str) -> List[str]:
        """Check if all referenced tables exist in schema"""
        errors = []
        try:
            parsed = sqlglot.parse_one(sql, read='postgres')
            available_tables = set(self.schema_reader.get_tables())
            
            # Extract table names from query
            for table in parsed.find_all(sqlglot.exp.Table):
                table_name = table.name
                if table_name.lower() not in {t.lower() for t in available_tables}:
                    errors.append(f"Table '{table_name}' does not exist in schema")
        except Exception as e:
            # Syntax error already caught in _check_syntax
            pass
        return errors
    
    def _check_columns(self, sql: str) -> List[str]:
        """Check if all referenced columns exist in their respective tables"""
        errors = []
        try:
            parsed = sqlglot.parse_one(sql, read='postgres')
            
            # Build a map of table -> columns
            table_columns = {}
            for table_name in self.schema_reader.get_tables():
                columns = self.schema_reader.get_columns_for_table(table_name)
                table_columns[table_name.lower()] = {col['name'].lower() for col in columns}
            
            # Extract columns from query
            for column in parsed.find_all(sqlglot.exp.Column):
                col_name = column.name
                table_name = column.table if hasattr(column, 'table') and column.table else None
                
                if table_name:
                    table_name_lower = table_name.lower()
                    if table_name_lower in table_columns:
                        if col_name.lower() not in table_columns[table_name_lower]:
                            errors.append(
                                f"Column '{col_name}' does not exist in table '{table_name}'"
                            )
        except Exception as e:
            # Syntax error already caught
            pass
        return errors
    
    def _check_joins(self, sql: str) -> List[str]:
        """Check if JOINs have proper ON conditions"""
        errors = []
        try:
            parsed = sqlglot.parse_one(sql, read='postgres')
            
            # Find all JOIN expressions
            for join in parsed.find_all(sqlglot.exp.Join):
                if not join.on:
                    errors.append("JOIN missing ON condition")
        except Exception as e:
            # Syntax error already caught
            pass
        return errors


# Singleton instance
sql_validator = SQLValidator()
