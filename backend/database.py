"""
Database service for SQLite operations
"""

import sqlite3
import logging
import os
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self, db_path: str = None):
        if db_path is None:
            # Try multiple possible database locations in order of preference
            possible_paths = [
                # 1. Environment variable (Docker setup)
                os.getenv("DATABASE_PATH"),
                # 2. Docker location
                "/data/db.sqlite",
                # 3. Local development - parent directory (project root)
                os.path.join(os.path.dirname(os.path.dirname(__file__)), "db.sqlite"),
                # 4. Current directory
                "db.sqlite"
            ]
            
            # Find the first path that exists
            db_path = None
            for path in possible_paths:
                if path and os.path.exists(path):
                    db_path = path
                    break
            
            # If none found, default to project root path for better error message
            if not db_path:
                current_dir = os.path.dirname(__file__)
                parent_dir = os.path.dirname(current_dir)
                db_path = os.path.join(parent_dir, "db.sqlite")
                
        self.db_path = db_path
        logger.info(f"Using database path: {self.db_path}")
        
        # Verify database file exists
        if not os.path.exists(self.db_path):
            logger.error(f"Database file not found at: {self.db_path}")
            available_paths = []
            for path in ["/data/db.sqlite", os.path.join(os.path.dirname(os.path.dirname(__file__)), "db.sqlite")]:
                if os.path.exists(path):
                    available_paths.append(path)
            if available_paths:
                logger.info(f"Available database files found at: {available_paths}")
            raise FileNotFoundError(f"Database file not found at: {self.db_path}")
        
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def get_schema(self) -> Dict[str, Any]:
        """Get database schema information"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            schema = {}
            for table in tables:
                # Get column information
                cursor.execute(f"PRAGMA table_info({table});")
                columns = cursor.fetchall()
                
                schema[table] = {
                    "columns": [
                        {
                            "name": col[1],
                            "type": col[2],
                            "nullable": not col[3],
                            "primary_key": bool(col[5])
                        }
                        for col in columns
                    ]
                }
                
                # Get sample data (first 3 rows)
                cursor.execute(f"SELECT * FROM {table} LIMIT 3;")
                sample_data = cursor.fetchall()
                column_names = [desc[0] for desc in cursor.description]
                
                schema[table]["sample_data"] = [
                    dict(zip(column_names, row)) for row in sample_data
                ]
            
            conn.close()
            return schema
            
        except Exception as e:
            logger.error(f"Error getting schema: {str(e)}")
            raise
    
    def execute_query(self, sql_query: str) -> List[Dict[str, Any]]:
        """Execute SQL query and return results"""
        try:
            # Security check: only allow SELECT statements
            sql_query = sql_query.strip()
            if not sql_query.upper().startswith('SELECT'):
                raise ValueError("Only SELECT queries are allowed")
            
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute(sql_query)
            results = cursor.fetchall()
            
            # Get column names
            column_names = [desc[0] for desc in cursor.description]
            
            # Convert to list of dictionaries
            result_dicts = [
                dict(zip(column_names, row)) for row in results
            ]
            
            conn.close()
            logger.info(f"Query executed successfully, returned {len(result_dicts)} rows")
            return result_dicts
            
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            raise