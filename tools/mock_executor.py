"""
PostgreSQL Database Executor
Executes SQL queries on a real PostgreSQL database
"""
from typing import Dict, Any, List
import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv
import time

load_dotenv()


class DatabaseExecutor:
    def __init__(self):
        self.connection_params = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 5432)),
            'database': os.getenv('DB_NAME', 'myapp'),
            'user': os.getenv('DB_USER', 'myapp_user'),
            'password': os.getenv('DB_PASSWORD', '')
        }
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(**self.connection_params)
            print(f"✅ Connected to PostgreSQL database: {self.connection_params['database']}")
        except Exception as e:
            print(f"❌ Failed to connect to database: {str(e)}")
            raise
    
    def _ensure_connection(self):
        """Ensure connection is alive, reconnect if needed"""
        if self.conn is None or self.conn.closed:
            self._connect()
    
    def execute(self, sql: str) -> Dict[str, Any]:
        """
        Execute SQL query on PostgreSQL database
        
        Args:
            sql: SQL query to execute
            
        Returns:
            Execution result with rows and metadata
        """
        self._ensure_connection()
        
        start_time = time.time()
        cursor = None
        
        try:
            cursor = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cursor.execute(sql)
            
            # Determine query type
            sql_upper = sql.strip().upper()
            
            if sql_upper.startswith('SELECT'):
                query_type = 'SELECT'
                rows = cursor.fetchall()
                rows_list = [dict(row) for row in rows]
                rows_affected = 0
                row_count = len(rows_list)
            elif sql_upper.startswith('INSERT'):
                query_type = 'INSERT'
                self.conn.commit()
                rows_affected = cursor.rowcount
                rows_list = []
                row_count = 0
            elif sql_upper.startswith('UPDATE'):
                query_type = 'UPDATE'
                self.conn.commit()
                rows_affected = cursor.rowcount
                rows_list = []
                row_count = 0
            elif sql_upper.startswith('DELETE'):
                query_type = 'DELETE'
                self.conn.commit()
                rows_affected = cursor.rowcount
                rows_list = []
                row_count = 0
            else:
                query_type = 'OTHER'
                self.conn.commit()
                rows_affected = 0
                rows_list = []
                row_count = 0
            
            execution_time = int((time.time() - start_time) * 1000)
            
            return {
                "status": "success",
                "query_type": query_type,
                "execution_time_ms": execution_time,
                "rows_affected": rows_affected,
                "row_count": row_count,
                "rows": rows_list,
                "message": f"Query executed successfully"
            }
            
        except psycopg2.Error as e:
            if self.conn:
                self.conn.rollback()
            return {
                "status": "error",
                "error": str(e),
                "error_code": e.pgcode if hasattr(e, 'pgcode') else None,
                "message": f"Database error: {str(e)}"
            }
        except Exception as e:
            if self.conn:
                self.conn.rollback()
            return {
                "status": "error",
                "error": str(e),
                "message": f"Execution error: {str(e)}"
            }
        finally:
            if cursor:
                cursor.close()
    
    def close(self):
        """Close database connection"""
        if self.conn and not self.conn.closed:
            self.conn.close()
            print("🔌 Database connection closed")
    
    def __del__(self):
        """Cleanup on deletion"""
        self.close()


# Singleton instance
db_executor = DatabaseExecutor()
