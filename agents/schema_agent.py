"""
Schema Agent
Retrieves and formats database schema information
"""
from typing import Dict, List, Any
from tools.schema_reader import schema_reader


class SchemaAgent:
    def __init__(self):
        self.schema_reader = schema_reader
    
    def retrieve_schema(self, required_tables: List[str] = None) -> Dict[str, Any]:
        """
        Retrieve schema information for specified tables
        
        Args:
            required_tables: List of table names to include (None = all tables)
            
        Returns:
            Dictionary containing schema information
        """
        # Get full schema
        full_schema = self.schema_reader.load_schema()
        
        if required_tables is None:
            # Return full schema
            formatted_schema = self.schema_reader.get_formatted_schema()
            return {
                "database": full_schema['database'],
                "tables": full_schema['tables'],
                "relationships": full_schema.get('relationships', []),
                "formatted": formatted_schema
            }
        
        # Filter schema to only required tables
        filtered_tables = [
            table for table in full_schema['tables']
            if table['name'] in required_tables
        ]
        
        # Get related tables to ensure JOINs are possible
        all_required = set(required_tables)
        for table_name in required_tables:
            related = self.schema_reader.get_related_tables(table_name)
            all_required.update(related)
        
        # Include related tables in schema
        filtered_tables = [
            table for table in full_schema['tables']
            if table['name'] in all_required
        ]
        
        # Filter relationships
        filtered_relationships = [
            rel for rel in full_schema.get('relationships', [])
            if rel['from'].split('.')[0] in all_required
            and rel['to'].split('.')[0] in all_required
        ]
        
        # Format filtered schema
        formatted = self._format_filtered_schema(
            full_schema['database'],
            filtered_tables,
            filtered_relationships
        )
        
        return {
            "database": full_schema['database'],
            "tables": filtered_tables,
            "relationships": filtered_relationships,
            "formatted": formatted
        }
    
    def _format_filtered_schema(
        self,
        db_name: str,
        tables: List[Dict],
        relationships: List[Dict]
    ) -> str:
        """Format filtered schema for LLM"""
        formatted = f"Database: {db_name}\n\n"
        formatted += "Tables:\n"
        
        for table in tables:
            formatted += f"\n{table['name']}:\n"
            for column in table['columns']:
                pk = " [PRIMARY KEY]" if column.get('primary_key') else ""
                fk = f" [FOREIGN KEY -> {column.get('foreign_key')}]" if column.get('foreign_key') else ""
                formatted += f"  - {column['name']} ({column['type']}){pk}{fk}\n"
        
        formatted += "\nRelationships:\n"
        for rel in relationships:
            formatted += f"  - {rel['from']} -> {rel['to']} ({rel['type']})\n"
        
        return formatted


# Singleton instance
schema_agent = SchemaAgent()
