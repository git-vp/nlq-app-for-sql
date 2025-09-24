# Natural Language Query App - Architecture Documentation

## Overview

The Natural Language Query App is a 3-tier full-stack application that enables users to interact with a database using natural language and receive data-driven insights or structured results. The app converts natural language questions into SQL queries using OpenAI's function calling capabilities and returns appropriate results with conversation context.

## High-Level Architecture

```
┌─────────────────┐    HTTP/JSON    ┌─────────────────┐    SQL     ┌─────────────────┐
│                 │   (REST API)    │                 │  Queries   │                 │
│   React         │◄───────────────►│   FastAPI       │◄──────────►│   SQLite        │
│   Frontend      │                 │   Backend       │            │   Database      │
│   (Port 4001)   │                 │   (Port 8000)   │            │   (db.sqlite)   │
│                 │                 │                 │            │                 │
└─────────────────┘                 └─────────────────┘            └─────────────────┘
                                             │
                                             │ Function Calls
                                             ▼
                                    ┌─────────────────┐
                                    │                 │
                                    │   OpenAI API    │
                                    │   (GPT-3.5)     │
                                    │                 │
                                    └─────────────────┘
```

## Detailed Component Architecture

### 1. Frontend Layer (React)

```
┌─────────────────────────────────────────────────────────────────┐
│                         React Frontend                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ QueryInterface  │  │ ResultDisplay   │  │ ConversationHist│ │
│  │                 │  │                 │  │                 │ │
│  │ • Input Form    │  │ • Table Display │  │ • Chat History  │ │
│  │ • Submit Button │  │ • Pagination    │  │ • Message List  │ │
│  │ • Error Display │  │ • Summary View  │  │ • Status Icons  │ │
│  │ • Loading State │  │ • SQL Preview   │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐                     │
│  │ LoadingSpinner  │  │ ResultPage      │                     │
│  │                 │  │                 │                     │
│  │ • Animation     │  │ • Shareable URL │                     │
│  │ • Status Text   │  │ • Static View   │                     │
│  └─────────────────┘  └─────────────────┘                     │
└─────────────────────────────────────────────────────────────────┘
```

**Key Features:**
- Real-time polling for async query results
- Conversation history with context preservation
- Pagination support for large datasets
- Responsive design with loading states
- Error handling and user feedback

### 2. Backend Layer (FastAPI)

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │    main.py      │  │ openai_service  │  │   database.py   │ │
│  │                 │  │                 │  │                 │ │
│  │ • REST Endpoints│  │ • LLM Interface │  │ • SQLite Conn   │ │
│  │ • CORS Setup    │  │ • Function Call │  │ • Query Exec    │ │
│  │ • Background    │  │ • Conversation  │  │ • Schema Info   │ │
│  │   Tasks         │  │   History       │  │ • Error Handle  │ │
│  │ • Validation    │  │ • Summary Gen   │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                 │
│  ┌─────────────────┐                                           │
│  │   storage.py    │                                           │
│  │                 │                                           │
│  │ • Persistent    │                                           │
│  │   Storage       │                                           │
│  │ • JSON Files    │                                           │
│  │ • Auto Cleanup  │                                           │
│  └─────────────────┘                                           │
└─────────────────────────────────────────────────────────────────┘
```

### 3. Data Flow Architecture

```
User Question Input
        │
        ▼
┌─────────────────┐
│ 1. Frontend     │
│    Submit Query │
└─────────────────┘
        │ POST /query
        ▼
┌─────────────────┐
│ 2. Backend      │
│    Create Task  │
└─────────────────┘
        │ Background Processing
        ▼
┌─────────────────┐
│ 3. OpenAI       │
│    Function     │
│    Calling      │
└─────────────────┘
        │ describe_tables + sqlite_query
        ▼
┌─────────────────┐
│ 4. Database     │
│    Execute SQL  │
└─────────────────┘
        │ Results
        ▼
┌─────────────────┐
│ 5. Result       │
│    Processing   │
└─────────────────┘
        │ Store + Format
        ▼
┌─────────────────┐
│ 6. Frontend     │
│    Display      │
└─────────────────┘
```

## API Endpoints

### Core Endpoints

| Endpoint | Method | Description | Request | Response |
|----------|--------|-------------|---------|----------|
| `/health` | GET | Health check | - | `{"status": "healthy"}` |
| `/schema` | GET | Database schema | - | `{"schema": {...}}` |
| `/query` | POST | Submit query | `{"question": str, "conversation_id": str?, "page": int?, "page_size": int?}` | `{"query_id": str, "conversation_id": str, "status": "processing"}` |
| `/query/{query_id}` | GET | Get results | `?page=int&page_size=int` | `QueryResult` object |
| `/conversations/{id}` | GET | Debug endpoint | - | Conversation history |

### Request/Response Flow

```
1. Submit Query
   POST /query
   {
     "question": "How many users are there?",
     "conversation_id": "uuid-123",  // optional
     "page": 1,                      // optional
     "page_size": 50                 // optional
   }
   
   Response:
   {
     "query_id": "uuid-456",
     "conversation_id": "uuid-123",
     "status": "processing"
   }

2. Poll for Results
   GET /query/uuid-456
   
   Response:
   {
     "query_id": "uuid-456",
     "status": "completed",
     "question": "How many users are there?",
     "sql_query": "SELECT COUNT(*) FROM users;",
     "result_type": "summary",
     "response": "There are 2000 users in the database.",
     "total_rows": 1,
     "page": 1,
     "page_size": 50,
     "created_at": "2025-09-15T14:23:47.554132",
     "completed_at": "2025-09-15T14:23:50.866494"
   }

3. Pagination (for table results)
   GET /query/uuid-456?page=2&page_size=50
   
   Response: (re-paginated results with new page data)
```

## OpenAI Integration Architecture

### Function Calling System

```
┌─────────────────────────────────────────────────────────────────┐
│                    OpenAI Function Calling                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  System Prompt:                                                 │
│  "You are an AI assistant that has access to a SQLite database.│
│   The database has tables: [tables]                            │
│   You MUST first use 'describe_tables' tool, then and only     │
│   then use 'sqlite_query' to execute the appropriate SQL query │
│   to answer the user's question."                              │
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐                     │
│  │ describe_tables │  │  sqlite_query   │                     │
│  │                 │  │                 │                     │
│  │ • Get schema    │  │ • Execute SQL   │                     │
│  │ • Table info    │  │ • Return data   │                     │
│  │ • Column types  │  │ • Error handle  │                     │
│  └─────────────────┘  └─────────────────┘                     │
└─────────────────────────────────────────────────────────────────┘
```

### Conversation Flow

```
User: "How many users are there?"
  │
  ▼
System Message + Function Definitions
  │
  ▼
AI: describe_tables() → Gets table schema
  │
  ▼
AI: sqlite_query("SELECT COUNT(*) FROM users;") → Executes query
  │
  ▼
AI Response: "There are 2000 users in the database."
  │
  ▼
Store in conversation history for context
```

## Database Architecture

### Schema Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        SQLite Database                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │    users    │  │  products   │  │   orders    │             │
│  │             │  │             │  │             │             │
│  │ • id (PK)   │  │ • id (PK)   │  │ • id (PK)   │             │
│  │ • name      │  │ • name      │  │ • user_id   │             │
│  │ • email     │  │ • price     │  │ • created   │             │
│  │ • password  │  │             │  │             │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │order_products│ │ addresses   │  │   carts     │             │
│  │             │  │             │  │             │             │
│  │ • id (PK)   │  │ • id (PK)   │  │ • id (PK)   │             │
│  │ • order_id  │  │ • user_id   │  │ • user_id   │             │
│  │ • product_id│  │ • address   │  │ • product_id│             │
│  │ • amount    │  │             │  │ • quantity  │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘

Sample Data:
• 2000 users
• 4000 products  
• Order history with relationships
• Shopping cart data
```

### Database Service Layer

```python
class DatabaseService:
    def get_connection() -> sqlite3.Connection
    def get_schema() -> Dict[str, List[str]]
    def execute_query(sql: str) -> List[Dict[str, Any]]
    def describe_table(table_name: str) -> List[Dict[str, str]]
```

## Storage & Persistence Architecture

### File-Based Storage System

```
backend/storage/
├── queries.json          # Query results and metadata
└── conversations.json    # Conversation history

Query Storage Format:
{
  "query_id": {
    "query_id": "uuid",
    "conversation_id": "uuid", 
    "status": "completed",
    "question": "user question",
    "sql_query": "generated SQL",
    "result_type": "table|summary",
    "table_data": [...],
    "response": "AI response",
    "total_rows": 2000,
    "page": 1,
    "page_size": 50,
    "created_at": "timestamp",
    "completed_at": "timestamp"
  }
}

Conversation Storage Format:
{
  "conversation_id": [
    {
      "role": "user",
      "content": "question"
    },
    {
      "role": "assistant", 
      "content": "response",
      "tool_calls": [...]
    }
  ]
}
```

### Auto-Cleanup System

- Automatically removes data older than 24 hours
- Runs during storage operations
- Prevents unlimited storage growth

## Logging Architecture

### Multi-Level Logging System

```
┌─────────────────────────────────────────────────────────────────┐
│                        Logging System                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Application Level:                                             │
│  • INFO: General application flow                              │
│  • ERROR: Error conditions and exceptions                      │
│  • DEBUG: Detailed debugging information                       │
│                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   main.py       │  │ openai_service  │  │  database.py    │ │
│  │                 │  │                 │  │                 │ │
│  │ • Request/Resp  │  │ • LLM Messages  │  │ • SQL Queries   │ │
│  │ • Background    │  │ • Tool Calls    │  │ • Connections   │ │
│  │   Tasks         │  │ • Conversation  │  │ • Errors        │ │
│  │ • Errors        │  │   Flow          │  │                 │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                 │
│  LLM Communication Logging:                                     │
│  📋 System messages and prompts                                │
│  👤 User questions and context                                 │
│  🤖 AI responses and tool calls                                │
│  🔧 Function execution results                                 │
│  ⚡ Processing timing and performance                          │
└─────────────────────────────────────────────────────────────────┘
```

### Log Examples

```
INFO:     Processing query abc-123: How many users are there?
INFO:     📋 Building conversation with 0 historical messages
INFO:     🤖 Sending request to OpenAI with 1 messages
INFO:     🔧 Function call: describe_tables with args: {}
INFO:     🔧 Function result: {'tables': {'users': ['id', 'name', 'email', 'password']}}
INFO:     🔧 Function call: sqlite_query with args: {'sql': 'SELECT COUNT(*) FROM users;'}
INFO:     ⚡ Executing SQL: SELECT COUNT(*) FROM users;
INFO:     🔧 Function result: {'results': [{'COUNT(*)': 2000}], 'row_count': 1}
INFO:     ✅ Query abc-123 completed successfully in 3.31s
```

## Security Architecture

### Data Protection

```
┌─────────────────────────────────────────────────────────────────┐
│                       Security Measures                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Input Validation:                                              │
│  • Query parameter sanitization                                │
│  • SQL injection prevention via OpenAI function calling        │
│  • Request size limits                                          │
│                                                                 │
│  Authentication & Authorization:                                │
│  • OpenAI API key environment variable                         │
│  • No direct SQL input from users                              │
│  • Controlled database access through AI                       │
│                                                                 │
│  CORS Configuration:                                            │
│  • Frontend-backend communication allowed                      │
│  • Restricted origins in production                            │
│                                                                 │
│  Data Privacy:                                                  │
│  • Local SQLite database                                       │
│  • No external data transmission except OpenAI                 │
│  • Automatic data cleanup (24-hour retention)                  │
└─────────────────────────────────────────────────────────────────┘
```

## Performance Architecture

### Optimization Strategies

```
┌─────────────────────────────────────────────────────────────────┐
│                    Performance Optimizations                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Backend:                                                       │
│  • Async request processing with background tasks              │
│  • Connection pooling for database                             │
│  • Result pagination to limit memory usage                     │
│  • Efficient JSON serialization                                │
│                                                                 │
│  Frontend:                                                      │
│  • Real-time polling with 1-second intervals                   │
│  • Loading states to improve perceived performance             │
│  • Efficient React state management                            │
│  • Client-side result caching                                  │
│                                                                 │
│  Database:                                                      │
│  • SQLite with proper indexing                                 │
│  • Query result limiting for large datasets                    │
│  • Efficient pagination with OFFSET/LIMIT                      │
│                                                                 │
│  Storage:                                                       │
│  • JSON file-based storage for quick access                    │
│  • Automatic cleanup to prevent storage bloat                  │
│  • In-memory caching during request processing                 │
└─────────────────────────────────────────────────────────────────┘
```

## Error Handling Architecture

### Comprehensive Error Management

```
┌─────────────────────────────────────────────────────────────────┐
│                      Error Handling Flow                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Frontend Errors:                                               │
│  • Network connectivity issues                                 │
│  • API response errors                                         │
│  • Pagination failures                                         │
│  • User input validation                                       │
│                                                                 │
│  Backend Errors:                                                │
│  • OpenAI API failures                                         │
│  • Database connection errors                                  │
│  • SQL execution errors                                        │
│  • Storage system failures                                     │
│                                                                 │
│  Error Response Format:                                         │
│  {                                                              │
│    "status": "failed",                                         │
│    "error": "Descriptive error message",                      │
│    "query_id": "uuid",                                         │
│    "created_at": "timestamp"                                   │
│  }                                                              │
│                                                                 │
│  Recovery Mechanisms:                                           │
│  • Automatic retry for transient failures                      │
│  • Graceful degradation for non-critical features             │
│  • User-friendly error messages                                │
│  • Comprehensive logging for debugging                         │
└─────────────────────────────────────────────────────────────────┘
```

## Deployment Architecture

### Development vs Production

```
Development Environment:
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ React Dev       │    │ FastAPI         │    │ SQLite File     │
│ Server          │    │ --reload        │    │ Local           │
│ localhost:4001  │    │ localhost:8000  │    │ db.sqlite       │
└─────────────────┘    └─────────────────┘    └─────────────────┘

Production Environment:
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ React Build     │    │ FastAPI         │    │ PostgreSQL      │
│ Static Files    │    │ Gunicorn/       │    │ or              │
│ Nginx/Apache    │    │ Uvicorn         │    │ MySQL           │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Configuration Management

### Environment Variables

```bash
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional
DATABASE_PATH=./db.sqlite
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:4001
STORAGE_CLEANUP_HOURS=24
```

### Package Management

```
Backend (Python):
├── Pipfile          # pipenv configuration
├── Pipfile.lock     # locked dependencies
└── Python 3.11.12  # pyenv managed

Frontend (Node.js):
├── package.json     # npm configuration
├── package-lock.json # locked dependencies
└── Node.js 16+      # requirement
```

This architecture provides a scalable, maintainable, and user-friendly natural language query system with comprehensive error handling, logging, and performance optimizations.