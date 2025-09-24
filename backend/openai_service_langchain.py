"""
LangChain-based OpenAI service for natural language to SQL conversion
Uses LangChain agents with function calling for more robust query handling
"""

import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    MessagesPlaceholder
)
from langchain.schema import SystemMessage
from langchain.agents import create_openai_functions_agent, AgentExecutor
from langchain.memory import ConversationBufferMemory
from langchain.tools import Tool
from pydantic.v1 import BaseModel

# Load environment variables from parent directory
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

from database import DatabaseService

logger = logging.getLogger(__name__)

class RunQueryArgsSchema(BaseModel):
    query: str

class DescribeTablesArgsSchema(BaseModel):
    table_names: List[str]

class OpenAIService:
    def __init__(self):
        # Initialize database service
        self.db_service = DatabaseService()
        
        # Initialize ChatOpenAI
        self.chat = ChatOpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            model="gpt-3.5-turbo",
            temperature=0
        )
        logger.info("🤖 LangChain ChatOpenAI initialized")
        
        # Store SQL results for frontend access
        self.sql_results = []
        
        # Initialize tools
        self.tools = self._create_tools()
        
        # Initialize agent
        self.agent = self._create_agent()
    
    def _create_tools(self):
        """Create LangChain tools for SQL operations"""
        
        def run_sqlite_query(query: str) -> str:
            """Execute SQL query and return results"""
            try:
                results = self.db_service.execute_query(query)
                
                # Store full results for frontend access
                self.sql_results.append({
                    "query": query,
                    "result": {
                        "full_results": results,
                        "column_names": list(results[0].keys()) if results else [],
                        "summary": ""  # Will be filled below
                    }
                })
                
                if not results:
                    summary = "Query returned no results."
                    self.sql_results[-1]["result"]["summary"] = summary
                    return summary
                
                row_count = len(results)
                if row_count <= 5:
                    # For small results, show all rows
                    summary = f"Query returned {row_count} row(s):\n" + "\n".join(str(result) for result in results)
                else:
                    # For large results, show count + first few rows
                    first_rows = "\n".join(str(result) for result in results[:3])
                    summary = f"Query returned {row_count} row(s). First 3 rows:\n{first_rows}\n... and {row_count - 3} more rows"
                
                # Store summary for LLM
                self.sql_results[-1]["result"]["summary"] = summary
                return summary
                    
            except Exception as e:
                error_msg = f"Error executing query: {str(e)}"
                # Store error in results too
                self.sql_results.append({
                    "query": query,
                    "result": {
                        "full_results": None,
                        "column_names": [],
                        "summary": error_msg
                    }
                })
                return error_msg
        
        def describe_tables(table_names: List[str]) -> str:
            """Get schema information for specified tables"""
            try:
                schema = self.db_service.get_schema()
                result = []
                
                for table_name in table_names:
                    if table_name in schema:
                        table_info = schema[table_name]
                        columns_info = []
                        
                        for col in table_info["columns"]:
                            col_desc = f"{col['name']} {col['type']}"
                            if col['primary_key']:
                                col_desc += " PRIMARY KEY"
                            if not col['nullable']:
                                col_desc += " NOT NULL"
                            columns_info.append(col_desc)
                        
                        result.append(f"Table '{table_name}':\n  Columns: {', '.join(columns_info)}")
                        
                        # Add sample data if available
                        if table_info.get("sample_data"):
                            sample = table_info["sample_data"][:2]  # First 2 rows
                            result.append(f"  Sample data: {sample}")
                    else:
                        result.append(f"Table '{table_name}' not found")
                
                return "\n\n".join(result)
                
            except Exception as e:
                return f"Error describing tables: {str(e)}"
        
        # Create LangChain tools
        query_tool = Tool.from_function(
            name="sqlite_query",
            description="Execute a SQL query against the database. Only use SELECT statements.",
            func=run_sqlite_query,
            args_schema=RunQueryArgsSchema
        )
        
        describe_tool = Tool.from_function(
            name="describe_tables",
            description="Get schema information for specified tables",
            func=describe_tables,
            args_schema=DescribeTablesArgsSchema
        )
        
        return [query_tool, describe_tool]
    
    def _create_agent(self):
        """Create the LangChain agent with memory"""
        
        # Get available tables for system prompt
        try:
            schema = self.db_service.get_schema()
            available_tables = list(schema.keys())
            tables_str = ", ".join(available_tables)
        except Exception as e:
            logger.error(f"Error getting database schema: {e}")
            tables_str = "unknown"
        
        # Create prompt template
        prompt = ChatPromptTemplate(
            messages=[
                SystemMessage(content=(
                    f"You are an AI assistant that helps users query a SQLite database. "
                    f"The database has tables: {tables_str}\n"
                    f"You MUST always use 'describe_tables' first to understand the table schema, "
                    f"then execute appropriate SQL queries using 'sqlite_query'. "
                    f"Only use SELECT statements for queries. "
                    f"Always provide clear explanations of your queries and results. "
                    f"When presenting results, format them clearly and provide insights when appropriate."
                )),
                MessagesPlaceholder(variable_name="chat_history"),
                HumanMessagePromptTemplate.from_template("{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad")
            ]
        )
        
        # Create memory
        memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        
        # Create agent using the newer API
        agent = create_openai_functions_agent(
            llm=self.chat,
            tools=self.tools,
            prompt=prompt
        )
        
        # Create agent executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=memory,
            verbose=True,
            max_iterations=5,
            early_stopping_method="generate"
        )
        
        return agent_executor
    
    async def process_query_with_history(
        self, 
        question: str, 
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Process a natural language question using LangChain agent
        
        Args:
            question: The user's natural language question
            conversation_history: Optional previous conversation history
            
        Returns:
            Dict containing the response, query results, and metadata
        """
        
        try:
            # Clear previous SQL results
            self.sql_results = []
            
            logger.info("=" * 80)
            logger.info("🚀 STARTING LANGCHAIN AGENT CONVERSATION")
            logger.info("=" * 80)
            logger.info(f"📝 Processing query: '{question}'")
            
            # Execute the agent
            start_time = datetime.now()
            logger.info("🔧 About to execute LangChain agent...")
            
            try:
                response = await self.agent.ainvoke({"input": question})
                # Extract the output from the response
                actual_response = response.get("output", "") if isinstance(response, dict) else str(response)
                logger.info(f"🔧 Agent execution completed. Response type: {type(response)}")
                logger.info(f"🔧 Raw response: {response}")
                logger.info(f"🔧 Extracted response: {actual_response}")
                response = actual_response
            except Exception as agent_error:
                logger.error(f"🔧 Agent execution failed: {str(agent_error)}")
                raise agent_error
                
            end_time = datetime.now()
            
            processing_time = (end_time - start_time).total_seconds()
            
            logger.info("🤖 LANGCHAIN AGENT RESPONSE:")
            logger.info(f"  💭 RESPONSE: {response}")
            logger.info(f"⏱️ Processing time: {processing_time:.2f} seconds")
            
            # Check if we have a valid response
            if not response or response.strip() == "":
                logger.warning("⚠️ Agent returned empty response")
                response = "I apologize, but I wasn't able to generate a response to your query. Please try rephrasing your question or ask about specific aspects of the data."
            
            # Determine result type based on response content
            result_type = "summary"  # LangChain responses are typically summaries with insights
            
            result = {
                "query_id": f"lc_{int(datetime.now().timestamp())}",
                "status": "completed",
                "question": question,
                "result_type": result_type,
                "summary": response,
                "table_data": None,  # LangChain handles formatting internally
                "total_rows": None,
                "page": 1,
                "page_size": 50,
                "error": None,
                "created_at": start_time.isoformat(),
                "completed_at": end_time.isoformat(),
                "processing_time": processing_time,
                "sql_query": "Generated by LangChain agent",  # Agent may execute multiple queries
                "sql_results": self.sql_results  # Include SQL results for main.py compatibility
            }
            
            logger.info("✅ LangChain processing completed successfully")
            logger.info("=" * 80)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ LangChain agent error: {str(e)}")
            return {
                "query_id": f"lc_error_{int(datetime.now().timestamp())}",
                "status": "failed",
                "question": question,
                "result_type": "error",
                "summary": None,
                "table_data": None,
                "total_rows": None,
                "page": 1,
                "page_size": 50,
                "error": f"LangChain agent error: {str(e)}",
                "created_at": datetime.now().isoformat(),
                "completed_at": datetime.now().isoformat(),
                "sql_results": getattr(self, 'sql_results', [])  # Include any SQL results collected before error
            }
    
    def get_schema(self) -> Dict[str, Any]:
        """Get database schema information"""
        return self.db_service.get_schema()