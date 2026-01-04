# Stock Analysis Chat Application

A full-stack application for interactive stock analysis using AI. Users can chat with an AI agent that provides comprehensive stock analysis using real-time market data.

## Features

- **Interactive Chat Interface** - Clean, modern React-based chat UI with real-time WebSocket updates
- **AI-Powered Analysis** - Uses Claude AI to provide detailed stock analysis
- **Real-Time Data** - Fetches live stock data using yfinance with async wrapper for non-blocking execution
- **Session Management** - Maintains conversation context across messages
- **Markdown Support** - Beautifully formatted responses with markdown
- **Dockerized** - Easy deployment with Docker Compose
- **Real-Time Tool Progress** - WebSocket updates show which tools are executing in real-time

## Architecture

- **Frontend**: React + Vite with WebSocket support for real-time updates
- **Backend**: FastAPI (Python) with async/await throughout
- **AI Agent**: LangChain + LangGraph with Claude (async execution)
- **Data Source**: yfinance wrapped in async interface for non-blocking I/O
- **Communication**: WebSocket for real-time tool progress, HTTP as fallback

## Prerequisites

- Docker and Docker Compose installed
- Anthropic API key (for Claude)

## Quick Start

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Set up environment variables**:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and add your Anthropic API key:
   ```
   ANTHROPIC_API_KEY=your_actual_api_key_here
   ```

3. **Start the application**:
   ```bash
   docker-compose up --build
   ```

4. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Usage

1. Open http://localhost:3000 in your browser
2. Type a question about a stock in the chat box
3. Examples:
   - "How is AAPL doing?"
   - "Compare AAPL, MSFT, and GOOGL"
   - "Is TSLA overvalued?"
   - "What's the dividend yield for KO?"

## Development

### Running Locally (without Docker)

#### Backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend:
```bash
cd frontend
npm install
npm run dev
```

### Project Structure

```
stock_analysis/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application initialization
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes.py        # API endpoints (HTTP + WebSocket)
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py       # Pydantic models
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── agent_service.py # Business logic wrapper
│   │       ├── websocket_manager.py # WebSocket connection management
│   │       ├── websocket_callback.py # LangChain async callbacks
│   │       ├── tool_descriptions.py # Tool name mappings
│   │       └── yfinance_async_wrapper.py # Async wrapper for yfinance
│   ├── agents/
│   │   ├── __init__.py
│   │   └── stock_agent.py       # LangChain agent setup
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── yf_tools.py          # Stock data tools (sync, legacy)
│   │   └── yf_tools_async.py    # Stock data tools (async, active)
│   ├── requirements.txt         # Python dependencies
│   └── Dockerfile               # Backend Docker configuration
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main React component
│   │   ├── App.css              # Styles
│   │   ├── main.jsx             # Entry point
│   │   └── index.css            # Global styles
│   ├── package.json             # Node dependencies
│   ├── vite.config.js           # Vite configuration
│   └── Dockerfile               # Frontend Docker configuration
├── docker-compose.yml           # Docker Compose configuration
└── README.md                     # This file
```

## API Endpoints

### `POST /api/chat`
Send a chat message and get stock analysis.

**Request:**
```json
{
  "message": "How is AAPL doing?",
  "session_id": "optional-session-id"
}
```

**Response:**
```json
{
  "analysis": "**ANALYSIS:**\n\n...",
  "current_price": "$150.00 (+2.5%)",
  "key_metrics": "Market Cap: $2.5T | P/E: 30.5",
  "session_id": "uuid-here"
}
```

### `GET /health`
Health check endpoint.

## Async yfinance Wrapper

The application uses an async wrapper around the yfinance library to enable non-blocking I/O operations. This allows the event loop to remain responsive and enables real-time WebSocket updates during tool execution.

### Implementation Details

The `YFinanceAsync` class (`backend/app/services/yfinance_async_wrapper.py`) wraps synchronous yfinance calls using `asyncio.to_thread()`:

- **Why async wrapper?**: yfinance uses synchronous HTTP requests which would block the event loop
- **Solution**: Wrap each yfinance call in `asyncio.to_thread()` to run in a thread pool
- **Benefits**: 
  - Event loop stays responsive for WebSocket updates
  - Better resource utilization
  - Enables concurrent tool execution when possible

### How It Works

```python
class YFinanceAsync:
    async def get_stock_info(self):
        # Wrap synchronous property access in thread pool
        info = await asyncio.to_thread(lambda: self.stock.info)
        return info
    
    async def get_stock_history(self, period: str = "1y"):
        # Wrap synchronous method call in thread pool
        data = await asyncio.to_thread(self.stock.history, period=period)
        return data
```

The async tools (`backend/tools/yf_tools_async.py`) use this wrapper to provide non-blocking stock data retrieval, allowing the agent to execute tools asynchronously while maintaining real-time progress updates via WebSocket.

## Environment Variables

- `ANTHROPIC_API_KEY`: Your Anthropic API key (required)

## Troubleshooting

1. **API Key Issues**: Make sure your `.env` file has the correct `ANTHROPIC_API_KEY`
2. **Port Conflicts**: If ports 3000 or 8000 are in use, modify `docker-compose.yml`
3. **Build Errors**: Try `docker-compose down` then `docker-compose up --build`
4. **CORS Issues**: Check that the frontend URL in `backend/main.py` matches your frontend port

## License

MIT

