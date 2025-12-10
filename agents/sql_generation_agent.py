"""
SQL Generation Agent
Generates SQL queries using vLLM and the SQL-R1-7B model
"""
from typing import Dict, Any
from pathlib import Path
from tools.vllm_llm import vllm_client


class SQLGenerationAgent:
    def __init__(self, prompt_template_path: str = "prompts/sql_prompt.txt"):
        self.prompt_template_path = Path(prompt_template_path)
        self.vllm_client = vllm_client
        self.prompt_template = self._load_prompt_template()
    
    def _load_prompt_template(self) -> str:
        """Load the SQL generation prompt template"""
        with open(self.prompt_template_path, 'r') as f:
            return f.read()
    
    async def generate_sql(
        self,
        intent: str,
        entities: list,
        filters: Dict[str, Any],
        required_tables: list,
        schema: str,
        original_query: str = ""
    ) -> Dict[str, Any]:
        """
        Generate SQL query using vLLM
        
        Args:
            intent: User query intent
            entities: Extracted entities
            filters: Extracted filters
            required_tables: Tables needed for query
            schema: Formatted database schema
            original_query: The original user query text
            
        Returns:
            Dictionary containing generated SQL and metadata
        """
        # Format the prompt - use original query instead of intent for better context
        prompt = self._format_prompt(
            intent=original_query if original_query else intent,
            entities=entities,
            filters=filters,
            required_tables=required_tables,
            schema=schema
        )
        
        # Generate SQL using vLLM
        try:
            generated_sql = await self.vllm_client.generate(
                prompt=prompt,
                max_tokens=256,  # Reduced to encourage concise output
                temperature=0.0,  # Zero temperature for most deterministic output
                top_p=0.9,
                stop=['\n\n', 'Explanation', 'Note:', '###', 'This query']  # Stop at explanations
            )
            
            # Clean up generated SQL
            sql = self._clean_sql(generated_sql)
            
            return {
                "sql": sql,
                "prompt": prompt,
                "raw_output": generated_sql,
                "status": "success"
            }
        except Exception as e:
            return {
                "sql": None,
                "prompt": prompt,
                "error": str(e),
                "status": "error"
            }
    
    def _format_prompt(
        self,
        intent: str,
        entities: list,
        filters: Dict[str, Any],
        required_tables: list,
        schema: str
    ) -> str:
        """Format the prompt using the template"""
        # Convert entities and filters to readable format
        entities_str = ", ".join(entities) if entities else "Not specified"
        filters_str = self._format_filters(filters)
        tables_str = ", ".join(required_tables) if required_tables else "Not specified"
        
        # Fill in the template
        prompt = self.prompt_template.format(
            intent=intent,
            entities=entities_str,
            filters=filters_str,
            required_tables=tables_str,
            schema=schema
        )
        
        return prompt
    
    def _format_filters(self, filters: Dict[str, Any]) -> str:
        """Format filters dictionary into readable string"""
        if not filters:
            return "No filters"
        
        filter_parts = []
        for key, value in filters.items():
            if key == 'time_range':
                filter_parts.append(f"Last {value['value']} {value['unit']}(s)")
            elif key == 'limit':
                filter_parts.append(f"Limit to top {value}")
            else:
                filter_parts.append(f"{key}: {value}")
        
        return ", ".join(filter_parts)
    
    def _clean_sql(self, sql: str) -> str:
        """Clean and format generated SQL"""
        # Remove markdown code blocks if present
        sql = sql.replace('```sql', '').replace('```', '').strip()
        
        # Remove common prefixes from model output
        prefixes_to_remove = [
            'assistant\n', 'assistant:', 'sql:', 'query:', 'answer:', 'response:',
            'here is the sql:', 'here\'s the sql:', 'the sql query is:', 'sql query:'
        ]
        
        sql_lower = sql.lower()
        for prefix in prefixes_to_remove:
            if sql_lower.startswith(prefix):
                sql = sql[len(prefix):].strip()
                sql_lower = sql.lower()
        
        # Find the first SQL statement keyword
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER', 'TRUNCATE', 'WITH']
        start_idx = -1
        found_keyword = None
        
        for keyword in sql_keywords:
            idx = sql.upper().find(keyword)
            if idx != -1 and (start_idx == -1 or idx < start_idx):
                start_idx = idx
                found_keyword = keyword
        
        if start_idx > 0:
            sql = sql[start_idx:]
        elif start_idx == -1:
            # No SQL keyword found
            return ""
        
        # For single-line queries, stop at first semicolon or period followed by space
        lines = sql.split('\n')
        if len(lines) == 1:
            # Single line - extract until semicolon or explanation markers
            if ';' in sql:
                sql = sql.split(';')[0].strip() + ';'
            # Remove text after common explanation patterns
            for marker in ['. The', '. This', '` statement', '` and', '` which', '` rather']:
                if marker in sql:
                    sql = sql.split(marker)[0].strip()
                    if not sql.endswith(';'):
                        sql += ';'
                    break
        else:
            # Multi-line - find where SQL ends
            end_markers = [
                '\n\n###', '\n\nExplanation', '\n\nNote:', '\n\n**', 
                '\nThis query', '\nThis SQL', '\n---', '\nExplanation:',
                '\nNote that', '\n\nBased on', '\nThe query', '\n###',
                '\nThe reference', '\nSince the'
            ]
            
            end_idx = len(sql)
            for marker in end_markers:
                idx = sql.find(marker)
                if idx != -1 and idx < end_idx:
                    end_idx = idx
            
            sql = sql[:end_idx].strip()
            
            # Extract just the SQL statement (stop at first semicolon after valid SQL)
            if ';' in sql:
                sql = sql.split(';')[0].strip() + ';'
        
        # Final cleanup - ensure it ends with semicolon
        sql = sql.strip()
        if sql and not sql.endswith(';'):
            sql += ';'
        
        return sql


# Singleton instance
sql_generation_agent = SQLGenerationAgent()
