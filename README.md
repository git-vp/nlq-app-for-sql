# Natural Language Query App

A full-stack application that enables users to interact with a database using natural language and receive data-driven insights or structured results. Built with React frontend, FastAPI backend, and SQLite database.

## Architecture

- **Frontend**: React application with query interface and result display
- **Backend**: FastAPI with async processing and OpenAI integration
- **Database**: SQLite with e-commerce sample data
- **AI**: OpenAI function calling for natural language to SQL conversion

## Features

- 🗣️ Natural language query interface
- 🔄 Conversation history support
- ⚡ Async query processing with status tracking
- 📱 Responsive web interface

## Prerequisites

- Node.js 16+ and npm
- Python 3.11+ (managed with pyenv recommended)
- OpenAI API key

## Quick Start

1. **Set up environment variables**:
   ```bash
   # Create .env file in project root
   echo "OPENAI_API_KEY=your_openai_api_key_here" > .env
   ```

2. **Install and start backend**:
   ```bash
   # Install Python dependencies with pipenv
   pipenv install
   
   # Start FastAPI server
   cd backend
   pipenv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Install and start frontend**:
   ```bash
   # In a new terminal
   cd frontend
   npm install
   npm start
   ```

4. **Access the application**:
   - Frontend: http://localhost:4001
   - Backend API: http://localhost:8000
   - API docs: http://localhost:4001/docs

## Usage Examples

Try these natural language queries:

- "What data can I query?"
- Depending on the results of the above query, further queries can be constructed like:
- "Show me the top 5 products by price" - if the data has products

## API Endpoints

- `POST /query` - Submit natural language query
- `GET /query/{query_id}` - Get query results
- `GET /schema` - Get database schema
- `GET /health` - Health check

## Database Schema

The SQLite database includes these tables:
- `users` - User accounts
- `products` - Product catalog
- `orders` - Order records
- `order_products` - Order line items
- `addresses` - User addresses
- `carts` - Shopping cart items

## Development

### Backend Development
```bash
# Using pipenv
pipenv shell  # Activate virtual environment
cd backend
pipenv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Or use the startup script
./start_backend.sh
```

### Frontend Development
```bash
cd frontend
npm start
```

## Architecture Details

### Query Processing Flow
1. User submits natural language question
2. Backend creates query ID and starts async processing
3. OpenAI converts question to SQL using function calling
4. SQL is executed against SQLite database
5. Results are formatted based on results i.e. aggregates like sum, average and paginated results
6. Frontend polls for results and displays them

### Conversation History & Persistence
The app maintains conversation context to handle follow-up questions like:
- "How many orders are there?"
- "Show me the details of the most recent ones"

**Persistent Storage:**
- Query results and conversation history are stored in `backend/storage/` 
- Data persists across server restarts
- Automatic cleanup of data older than 24 hours
- Storage files: `queries.json` and `conversations.json`


## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request