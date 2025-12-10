"""
Schema Reader Tool
Reads database schema from PostgreSQL database dynamically
"""
import json
from pathlib import Path
from typing import Dict, List, Any
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()


class SchemaReader:
    def __init__(self, schema_path: str = "schema/schema.json"):
        self.schema_path = Path(schema_path)
        self.schema_cache = None
        self.use_live_schema = os.getenv('USE_LIVE_SCHEMA', 'true').lower() == 'true'
    
    def load_schema(self) -> Dict[str, Any]:
        """Load schema from PostgreSQL database or JSON file"""
        if self.schema_cache is None:
            if self.use_live_schema:
                try:
                    self.schema_cache = self._load_from_database()
                    print("✅ Loaded schema from PostgreSQL database")
                except Exception as e:
                    print(f"⚠️ Failed to load schema from database: {e}, falling back to JSON")
                    self.schema_cache = self._load_from_json()
            else:
                self.schema_cache = self._load_from_json()
        return self.schema_cache
    
    def _load_from_json(self) -> Dict[str, Any]:
        """Load schema from JSON file"""
        with open(self.schema_path, 'r') as f:
            return json.load(f)
    
    def _load_from_database(self) -> Dict[str, Any]:
        """Load schema directly from PostgreSQL database"""
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', 5432)),
            database=os.getenv('DB_NAME', 'myapp'),
            user=os.getenv('DB_USER', 'myapp_user'),
            password=os.getenv('DB_PASSWORD', '')
        )
        
        try:
            cursor = conn.cursor()
            
            # Get database name
            cursor.execute("SELECT current_database();")
            db_name = cursor.fetchone()[0]
            
            # Get all tables
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """)
            table_names = [row[0] for row in cursor.fetchall()]
            
            tables = []
            relationships = []
            
            for table_name in table_names:
                # Get columns for each table
                cursor.execute("""
                    SELECT 
                        column_name,
                        data_type,
                        character_maximum_length,
                        is_nullable,
                        column_default
                    FROM information_schema.columns
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                    ORDER BY ordinal_position;
                """, (table_name,))
                
                columns = []
                for col in cursor.fetchall():
                    col_name, data_type, max_length, nullable, default = col
                    
                    # Format data type
                    if max_length:
                        type_str = f"{data_type.upper()}({max_length})"
                    else:
                        type_str = data_type.upper()
                    
                    col_info = {
                        "name": col_name,
                        "type": type_str
                    }
                    
                    # Check if primary key
                    cursor.execute("""
                        SELECT COUNT(*) 
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu 
                        ON tc.constraint_name = kcu.constraint_name
                        WHERE tc.table_name = %s 
                        AND kcu.column_name = %s
                        AND tc.constraint_type = 'PRIMARY KEY';
                    """, (table_name, col_name))
                    
                    if cursor.fetchone()[0] > 0:
                        col_info["primary_key"] = True
                    
                    # Check if foreign key
                    cursor.execute("""
                        SELECT 
                            ccu.table_name,
                            ccu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu 
                        ON tc.constraint_name = kcu.constraint_name
                        JOIN information_schema.constraint_column_usage ccu 
                        ON ccu.constraint_name = tc.constraint_name
                        WHERE tc.table_name = %s 
                        AND kcu.column_name = %s
                        AND tc.constraint_type = 'FOREIGN KEY';
                    """, (table_name, col_name))
                    
                    fk_result = cursor.fetchone()
                    if fk_result:
                        ref_table, ref_column = fk_result
                        col_info["foreign_key"] = f"{ref_table}.{ref_column}"
                        
                        # Add to relationships
                        relationships.append({
                            "from": f"{table_name}.{col_name}",
                            "to": f"{ref_table}.{ref_column}",
                            "type": "many-to-one"
                        })
                    
                    columns.append(col_info)
                
                tables.append({
                    "name": table_name,
                    "columns": columns
                })
            
            return {
                "database": db_name,
                "tables": tables,
                "relationships": relationships
            }
            
        finally:
            cursor.close()
            conn.close()
    
    def get_formatted_schema(self) -> str:
        """Format schema for LLM consumption"""
        schema = self.load_schema()
        
        formatted = f"Database: {schema['database']}\n\n"
        formatted += "Tables:\n"
        
        for table in schema['tables']:
            formatted += f"\n{table['name']}:\n"
            for column in table['columns']:
                pk = " [PRIMARY KEY]" if column.get('primary_key') else ""
                fk = f" [FOREIGN KEY -> {column.get('foreign_key')}]" if column.get('foreign_key') else ""
                formatted += f"  - {column['name']} ({column['type']}){pk}{fk}\n"
        
        formatted += "\nRelationships:\n"
        for rel in schema.get('relationships', []):
            formatted += f"  - {rel['from']} -> {rel['to']} ({rel['type']})\n"
        
        return formatted
    
    def get_tables(self) -> List[str]:
        """Get list of all table names"""
        schema = self.load_schema()
        return [table['name'] for table in schema['tables']]
    
    def get_columns_for_table(self, table_name: str) -> List[Dict[str, Any]]:
        """Get columns for a specific table"""
        schema = self.load_schema()
        for table in schema['tables']:
            if table['name'] == table_name:
                return table['columns']
        return []
    
    def get_related_tables(self, table_name: str) -> List[str]:
        """Get tables related to the given table"""
        schema = self.load_schema()
        related = set()
        
        for rel in schema.get('relationships', []):
            from_table = rel['from'].split('.')[0]
            to_table = rel['to'].split('.')[0]
            
            if from_table == table_name:
                related.add(to_table)
            elif to_table == table_name:
                related.add(from_table)
        
        return list(related)


# Singleton instance
schema_reader = SchemaReader()
