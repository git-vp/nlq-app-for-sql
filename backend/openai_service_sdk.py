"""
OpenAI service for natural language to SQL conversion with conversation history
Based on the openai-version implementation
"""

import openai
import json
import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables from parent directory
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

from database import DatabaseService

logger = logging.getLogger(__name__)

class OpenAIService:
    def __init__(self):
        # Initialize OpenAI client
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
        self.db_service = DatabaseService()
        
        # Function definitions for OpenAI
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "sqlite_query",
                    "description": "Run a sqlite query and return the results",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The SQL query to execute"
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "describe_tables",
                    "description": "Given a list of table names, return the schema of those tables",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "table_names": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of table names to describe"
                            }
                        },
                        "required": ["table_names"]
                    }
                }
            }
        ]
        
    def _get_table_list(self) -> str:
        """Get list of available tables"""
        try:
            schema = self.db_service.get_schema()
            if not schema:
                raise Exception("No tables found in database")
            return ", ".join(schema.keys())
        except Exception as e:
            logger.error(f"Error getting table list: {str(e)}")
            raise  # Re-raise the exception instead of hiding it
    
    def _describe_tables(self, table_names: List[str]) -> str:
        """Get schema information for specified tables"""
        try:
            schema = self.db_service.get_schema()
            result = []
            
            for table_name in table_names:
                if table_name in schema:
                    table_info = schema[table_name]
                    columns = []
                    for col in table_info["columns"]:
                        col_desc = f"{col['name']} ({col['type']})"
                        if col['primary_key']:
                            col_desc += " PRIMARY KEY"
                        columns.append(col_desc)
                    
                    result.append(f"CREATE TABLE {table_name} (\\n    {', '.join(columns)}\\n);")
            
            return "\\n\\n".join(result)
        except Exception as e:
            logger.error(f"Error describing tables: {str(e)}")
            return f"Error: {str(e)}"
    
    def _execute_sqlite_query(self, query: str) -> Dict[str, Any]:
        """Execute SQLite query and return results with summary"""
        try:
            logger.info(f"🗃️ EXECUTING SQL: {query}")
            results = self.db_service.execute_query(query)
            
            # Create summary for LLM to save tokens
            if not results:
                summary = "Query returned no results."
                logger.info("📊 SQL RESULT: 0 rows returned")
            else:
                row_count = len(results)
                logger.info(f"📊 SQL RESULT: {row_count} rows returned")
                if row_count <= 5:
                    # For small results, show all rows
                    summary = f"Query returned {row_count} row(s):\\n" + "\\n".join(str(list(row.values())) for row in results)
                    logger.info(f"📄 SAMPLE DATA: {results}")
                else:
                    # For large results, show count + first few rows
                    first_rows = "\\n".join(str(list(row.values())) for row in results[:2])
                    summary = f"Query returned {row_count} row(s). First 2 rows:\\n{first_rows}\\n... and {row_count - 2} more rows"
                    logger.info(f"📄 SAMPLE DATA (first 2): {results[:2]}")
            
            return {
                "full_results": results,
                "column_names": list(results[0].keys()) if results else [],
                "summary": summary
            }
        except Exception as e:
            error_msg = f"The following error occurred: {str(e)}"
            logger.error(f"❌ SQL ERROR: {error_msg}")
            return {
                "full_results": None,
                "column_names": [],
                "summary": error_msg
            }
    
    def _execute_function(self, function_name: str, arguments: Dict[str, Any], for_llm: bool = True):
        """Execute a function call with the given arguments"""
        if function_name == "sqlite_query":
            result = self._execute_sqlite_query(arguments["query"])
            if for_llm:
                return result["summary"]  # Send only summary to LLM
            else:
                return result  # Return full dict for UI
        elif function_name == "describe_tables":
            return self._describe_tables(arguments["table_names"])
        else:
            return f"Unknown function: {function_name}"
    
    async def process_query_with_history(self, question: str, conversation_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process natural language query with conversation history
        Returns both the response and any SQL results
        """
        try:
            # Initialize conversation if not provided
            if conversation_history is None:
                conversation_history = []
            
            logger.info(f"📥 Input validation - question: '{question}', history: {len(conversation_history)} messages")
            
            # Validate conversation history
            if not isinstance(conversation_history, list):
                logger.error(f"❌ Conversation history is not a list: {type(conversation_history)}")
                conversation_history = []
            
            # Filter out None messages from conversation history
            clean_conversation_history = []
            for i, msg in enumerate(conversation_history):
                if msg is None:
                    logger.warning(f"⚠️ Skipping None message at index {i}")
                    continue
                if not isinstance(msg, dict):
                    logger.warning(f"⚠️ Skipping non-dict message at index {i}: {type(msg)}")
                    continue
                if "role" not in msg:
                    logger.warning(f"⚠️ Skipping message without role at index {i}: {msg}")
                    continue
                # Note: content can be None for assistant messages with tool_calls, so don't require it
                clean_conversation_history.append(msg)
            
            logger.info(f"📋 Cleaned conversation history: {len(clean_conversation_history)} valid messages")
            
            # Build conversation messages
            messages = []
            
            # Add system message
            try:
                tables = self._get_table_list()
                system_message = {
                    "role": "system",
                    "content": (
                        f"You are an AI assistant that has access to a SQLite database. "
                        f"The database has tables: {tables}\\n"
                        f"You MUST first use the 'describe_tables' tool, then and only then use 'sqlite_query' to execute the appropriate SQL query to answer the user's question. "
                        f"Always execute the query and provide the actual results."
                    )
                }
                messages.append(system_message)
            except Exception as e:
                logger.error(f"Failed to get database schema: {str(e)}")
                return {
                    "status": "failed",
                    "error": f"Cannot access database schema: {str(e)}",
                    "result_type": "error"
                }
            
            # Add conversation history
            messages.extend(clean_conversation_history)
            
            # Add current user question
            messages.append({
                "role": "user",
                "content": question
            })
            
            logger.info("=" * 80)
            logger.info("🚀 STARTING LLM CONVERSATION")
            logger.info("=" * 80)
            logger.info(f"📝 Processing query: '{question}'")
            logger.info(f"📋 Total messages in conversation: {len(messages)}")
            
            # Log all messages being sent to LLM
            logger.info("💬 CONVERSATION MESSAGES SENT TO LLM:")
            for i, msg in enumerate(messages):
                role = msg['role'].upper()
                content = msg.get('content') or 'N/A'  # Handle None content
                content_str = str(content)  # Convert to string to be safe
                logger.info(f"  [{i+1}] {role}: {content_str[:200]}{'...' if len(content_str) > 200 else ''}")
                if msg.get('tool_calls'):
                    logger.info(f"      🔧 TOOL_CALLS: {msg['tool_calls']}")
            logger.info("-" * 60)
            
            # Store SQL results for return
            sql_results = []
            max_iterations = 10
            iteration = 0
            
            while iteration < max_iterations:
                iteration += 1
                
                logger.info(f"🔄 ITERATION {iteration}")
                
                # Get response from OpenAI
                try:
                    response = self.client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=messages,
                        tools=self.tools,
                        tool_choice="auto"
                    )
                except Exception as openai_error:
                    logger.error(f"❌ OpenAI API error: {openai_error}")
                    raise
                
                # Validate response
                if not response or not response.choices:
                    logger.error("❌ Invalid OpenAI response: no choices")
                    raise ValueError("Invalid OpenAI response: no choices")
                
                # Log token usage
                usage = response.usage
                if usage:
                    logger.info(f"📊 Token Usage - Prompt: {usage.prompt_tokens}, Completion: {usage.completion_tokens}, Total: {usage.total_tokens}")
                else:
                    logger.warning("⚠️ No usage data in OpenAI response")
                
                message = response.choices[0].message
                if not message:
                    logger.error("❌ No message in OpenAI response choice")
                    raise ValueError("No message in OpenAI response choice")
                
                # Log LLM response
                logger.info("🤖 LLM RESPONSE:")
                if message.content:
                    logger.info(f"  💭 CONTENT: {message.content}")
                if message.tool_calls:
                    logger.info(f"  🔧 TOOL_CALLS: {len(message.tool_calls)} tools requested")
                    for i, tool_call in enumerate(message.tool_calls):
                        logger.info(f"    [{i+1}] {tool_call.function.name}({tool_call.function.arguments})")
                
                # Add assistant message to conversation
                assistant_message = {
                    "role": "assistant",
                    "content": message.content
                }
                if message.tool_calls:
                    assistant_message["tool_calls"] = [
                        {
                            "id": tool_call.id,
                            "type": tool_call.type,
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_call.function.arguments
                            }
                        }
                        for tool_call in message.tool_calls
                    ]
                messages.append(assistant_message)
                
                # If no tool calls, return the response
                if not message.tool_calls:
                    final_response = message.content or "I apologize, but I couldn't generate a response."
                    logger.info("✅ CONVERSATION COMPLETE - No more tools to call")
                    logger.info(f"📤 FINAL RESPONSE: {final_response}")
                    logger.info("=" * 80)
                    
                    return {
                        "response": final_response,
                        "sql_results": sql_results,
                        "conversation_history": messages[1:]  # Exclude system message
                    }
                
                # Execute tool calls
                for tool_call in message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"⚙️ EXECUTING TOOL: {function_name}")
                    logger.info(f"   📥 INPUT: {function_args}")
                    
                    # Execute function and get result for LLM
                    function_result_for_llm = self._execute_function(function_name, function_args, for_llm=True)
                    
                    logger.info(f"   📤 OUTPUT (for LLM): {function_result_for_llm[:200]}{'...' if len(str(function_result_for_llm)) > 200 else ''}")
                    
                    # Store full results for UI if it's a SQL query
                    if function_name == "sqlite_query":
                        full_result = self._execute_function(function_name, function_args, for_llm=False)
                        sql_results.append({
                            "query": function_args.get("query", ""),
                            "result": full_result
                        })
                        logger.info(f"   💾 STORED FULL RESULT: {len(full_result.get('full_results', []))} rows for UI")
                    
                    # Add function result to conversation
                    tool_message = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(function_result_for_llm)
                    }
                    messages.append(tool_message)
                    logger.info(f"   ➕ ADDED TOOL RESPONSE TO CONVERSATION")
                
                logger.info("-" * 60)
            
            # Max iterations reached
            logger.warning("⚠️ MAX ITERATIONS REACHED - Ending conversation")
            logger.info("=" * 80)
            return {
                "response": "Maximum iterations reached. Please try a simpler query.",
                "sql_results": sql_results,
                "conversation_history": messages[1:]  # Exclude system message
            }
            
        except Exception as e:
            logger.error(f"❌ ERROR in process_query_with_history: {str(e)}")
            logger.error(f"❌ Error type: {type(e)}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            logger.error(f"❌ Question: {question}")
            logger.error(f"❌ Conversation history type: {type(conversation_history)}")
            logger.error(f"❌ Conversation history: {conversation_history}")
            logger.info("=" * 80)
            raise
    
    async def generate_summary(self, question: str, results: List[Dict[str, Any]]) -> str:
        """Generate a summary of query results"""
        try:
            # Limit results for summary generation
            sample_results = results[:100] if len(results) > 100 else results
            
            system_prompt = """You are a data analyst. Generate a clear, concise summary of the query results.
Focus on key insights, trends, and important numbers. Keep it under 200 words."""

            user_prompt = f"""
Original question: {question}

Query results ({len(results)} total rows):
{json.dumps(sample_results, indent=2, default=str)}

Provide a summary that answers the original question and highlights key insights.
"""

            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            summary = response.choices[0].message.content.strip()
            logger.info(f"Generated summary: {summary[:100]}...")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            raise