"""
FastAPI backend for Natural Language Query App
Provides endpoints for natural language to SQL conversion and execution
"""

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uuid
import sqlite3
import json
import asyncio
from datetime import datetime
import logging
import os
from dotenv import load_dotenv

# Load environment variables from parent directory
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

from openai_service import OpenAIService
from database import DatabaseService
from storage import storage

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="NL Query API", version="1.0.0")

@app.on_event("startup")
async def startup_event():
    """Clean up old data on startup"""
    logger.info("🚀 Application starting up")
    storage.cleanup_old_data(hours=24)
    logger.info("✅ Startup complete")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
db_service = DatabaseService()
openai_service = OpenAIService()

class QueryRequest(BaseModel):
    question: str
    page: Optional[int] = 1
    page_size: Optional[int] = 50
    conversation_id: Optional[str] = None

class QueryResponse(BaseModel):
    query_id: str
    conversation_id: str
    status: str  # "processing", "completed", "failed"
    
class QueryResult(BaseModel):
    query_id: str
    status: str
    question: Optional[str] = None
    sql_query: Optional[str] = None
    result_type: Optional[str] = None  # "summary" or "table"
    summary: Optional[str] = None
    table_data: Optional[List[Dict[str, Any]]] = None
    total_rows: Optional[int] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/schema")
async def get_schema():
    """Get database schema for LLM prompt engineering"""
    try:
        schema = db_service.get_schema()
        return {"schema": schema}
    except Exception as e:
        logger.error(f"Error getting schema: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving schema")

@app.post("/query", response_model=QueryResponse)
async def submit_query(request: QueryRequest, background_tasks: BackgroundTasks):
    """Submit a natural language query for processing"""
    query_id = str(uuid.uuid4())
    
    # Use existing conversation_id or create new one
    conversation_id = request.conversation_id or str(uuid.uuid4())
    
    # Initialize query in persistent store
    storage.set_query(query_id, {
        "query_id": query_id,
        "conversation_id": conversation_id,
        "status": "processing",
        "question": request.question,
        "page": request.page,
        "page_size": request.page_size,
        "created_at": datetime.now().isoformat()
    })
    
    # Start background processing
    background_tasks.add_task(process_query, query_id, request, conversation_id)
    
    return QueryResponse(query_id=query_id, conversation_id=conversation_id, status="processing")

@app.get("/query/{query_id}", response_model=QueryResult)
async def get_query_result(query_id: str, page: int = 1, page_size: int = 50):
    """Get query status and results with optional pagination"""
    result = storage.get_query(query_id)
    if not result:
        raise HTTPException(status_code=404, detail="Query not found")
    
    # If query is not completed, return as-is
    if result.get("status") != "completed":
        return QueryResult(**result)
    
    # If requesting different pagination than stored, re-paginate the full results
    stored_page = result.get("page", 1)
    stored_page_size = result.get("page_size", 50)
    
    if page != stored_page or page_size != stored_page_size:
        # Need to re-paginate - check if we have the full results or SQL query to re-execute
        sql_query = result.get("sql_query")
        if sql_query and result.get("result_type") == "table":
            try:
                # Re-execute the query with new pagination
                logger.info(f"Re-paginating query {query_id} for page {page}, page_size {page_size}")
                full_results = db_service.execute_query(sql_query)
                
                # Apply pagination
                start_idx = (page - 1) * page_size
                end_idx = start_idx + page_size
                paginated_data = full_results[start_idx:end_idx]
                
                # Update result with new pagination
                result["table_data"] = paginated_data
                result["page"] = page
                result["page_size"] = page_size
                # total_rows should remain the same
                
            except Exception as e:
                logger.error(f"Error re-paginating query {query_id}: {str(e)}")
                # Fall back to original result
                pass
    
    return QueryResult(**result)

@app.get("/conversations/{conversation_id}")
async def get_conversation_history(conversation_id: str):
    """Get conversation history for debugging"""
    history = storage.get_conversation(conversation_id)
    return {"conversation_id": conversation_id, "history": history, "message_count": len(history)}

@app.get("/debug/storage")
async def debug_storage():
    """Debug endpoint to view storage state"""
    return {
        "queries": len(storage.get_all_queries()),
        "conversations": len(storage.get_all_conversations()),
        "conversation_ids": list(storage.get_all_conversations().keys())
    }

async def process_query(query_id: str, request: QueryRequest, conversation_id: str):
    """Background task to process natural language query with conversation history"""
    try:
        logger.info(f"Processing query {query_id}: {request.question}")
        
        # Get conversation history from persistent storage
        conversation_history = storage.get_conversation(conversation_id)
        logger.info(f"🔄 Retrieved conversation history: {len(conversation_history)} messages")
        
        # Process query with OpenAI service
        result = await openai_service.process_query_with_history(request.question, conversation_history)
        
        # Store the original conversation history for now - we'll update it below if needed
        original_conversation_history = result.get("conversation_history")
        logger.info(f"📋 OpenAI returned conversation history: {type(original_conversation_history)}, length: {len(original_conversation_history) if original_conversation_history else 'None'}")
        
        # Extract SQL results if any
        sql_results = result.get("sql_results", []) if result else []
        # Handle both OpenAI SDK (uses "response") and LangChain (uses "summary") formats
        response_text = result.get("summary") or result.get("response", "No response") if result else "No response"
        
        logger.info(f"📤 Extracted from result: {len(sql_results)} SQL results, response: '{response_text[:50]}...'")
        
        if not result:
            logger.error("❌ OpenAI service returned None result")
            raise ValueError("OpenAI service returned None result")
        
        # Determine result type and process accordingly
        if sql_results and len(sql_results) > 0:
            # Get the first (and usually only) SQL result
            sql_result = sql_results[0]
            if not sql_result or "result" not in sql_result:
                logger.error(f"❌ Invalid SQL result structure: {sql_result}")
                raise ValueError("Invalid SQL result structure")
                
            result_data = sql_result["result"]
            if not result_data:
                logger.error(f"❌ SQL result data is None")
                raise ValueError("SQL result data is None")
                
            full_results = result_data.get("full_results", [])
            sql_query = sql_result.get("query", "Unknown query")
            
            logger.info(f"🔍 Processing SQL result: query='{sql_query}', results={len(full_results) if full_results else 0} rows")
            
            # Determine how to present results based on data size and query type
            result_count = len(full_results) if full_results else 0
            is_aggregate_query = is_simple_aggregate(request.question)
            
            logger.info(f"🎯 Result Processing Decision:")
            logger.info(f"   📊 Result count: {result_count}")
            logger.info(f"   🔢 Is aggregate query: {is_aggregate_query}")
            logger.info(f"   💭 LLM response: '{response_text}'")
            
            if result_count <= 5 or is_aggregate_query:
                # Small results or aggregate queries: use LLM's direct response
                logger.info(f"   ✅ Using LLM's direct response")
                storage.update_query(query_id, {
                    "status": "completed",
                    "sql_query": sql_query,
                    "result_type": "summary",
                    "summary": response_text,  # Use LLM's response directly
                    "response": response_text,
                    "total_rows": result_count,
                    "completed_at": datetime.now().isoformat()
                })
                
                # Use original conversation history for simple responses
                storage.set_conversation(conversation_id, original_conversation_history or [])
                logger.info(f"💾 Stored original conversation history for simple response")
            else:
                # Large results: show table to user, create brief summary for conversation history
                logger.info(f"   📊 Showing table with brief summary for conversation")
                
                # Create brief summary for conversation history (saves tokens)
                columns = list(full_results[0].keys()) if full_results else []
                brief_summary = f"Query returned {result_count} rows with columns: {', '.join(columns)}"
                
                # Apply pagination for frontend
                start_idx = (request.page - 1) * request.page_size
                end_idx = start_idx + request.page_size
                paginated_results = full_results[start_idx:end_idx]
                
                storage.update_query(query_id, {
                    "status": "completed",
                    "sql_query": sql_query,
                    "result_type": "table",
                    "table_data": paginated_results,
                    "response": response_text,
                    "summary_for_conversation": brief_summary,  # Brief summary for LLM history
                    "total_rows": result_count,
                    "page": request.page,
                    "page_size": request.page_size,
                    "completed_at": datetime.now().isoformat()
                })
                
                # Update conversation history to use brief summary instead of full LLM response
                # This saves tokens in future conversations
                try:
                    if original_conversation_history is not None:
                        modified_conversation_history = original_conversation_history.copy()
                        if modified_conversation_history:
                            # Replace the last assistant message with brief summary
                            for i in range(len(modified_conversation_history) - 1, -1, -1):
                                if modified_conversation_history[i] and modified_conversation_history[i].get("role") == "assistant":
                                    modified_conversation_history[i] = {
                                        "role": "assistant", 
                                        "content": brief_summary
                                    }
                                    break
                        storage.set_conversation(conversation_id, modified_conversation_history)
                        logger.info(f"💾 Updated conversation history with brief summary for large table result")
                    else:
                        logger.warning(f"⚠️ original_conversation_history is None, skipping history update")
                        storage.set_conversation(conversation_id, [])
                except Exception as e:
                    logger.error(f"❌ Error updating conversation history: {e}")
                    # Fallback to original history
                    storage.set_conversation(conversation_id, original_conversation_history or [])
        else:
            # No SQL results, just return the response
            storage.update_query(query_id, {
                "status": "completed",
                "result_type": "summary",
                "summary": response_text,
                "response": response_text,
                "completed_at": datetime.now().isoformat()
            })
            
            # Use original conversation history for non-SQL responses
            storage.set_conversation(conversation_id, original_conversation_history or [])
            logger.info(f"💾 Stored original conversation history for non-SQL response")
            
    except Exception as e:
        logger.error(f"❌ Error processing query {query_id}: {str(e)}")
        logger.error(f"❌ Error type: {type(e)}")
        import traceback
        logger.error(f"❌ Traceback: {traceback.format_exc()}")
        
        # Ensure conversation store is still updated even on error
        if 'conversation_id' in locals() and not storage.get_conversation(conversation_id):
            storage.set_conversation(conversation_id, [])
        
        storage.update_query(query_id, {
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now().isoformat()
        })

def is_simple_aggregate(question: str) -> bool:
    """Determine if question is asking for a simple aggregate (count, sum, average, etc.)"""
    aggregate_keywords = [
        "how many", "count", "total", "sum", "average", "mean", "max", "min",
        "highest", "lowest", "largest", "smallest"
    ]
    question_lower = question.lower()
    return any(keyword in question_lower for keyword in aggregate_keywords)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)