"""API routes for the stock analysis application."""
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from app.models.schemas import ChatMessage, ChatResponse
from app.services.agent_service import process_chat_message
from app.services.websocket_manager import websocket_manager
from app.services.websocket_callback import WebSocketCallbackHandler
import asyncio
import uuid

router = APIRouter()


@router.get("/session")
async def get_session():
    """Get a new session ID."""
    import uuid
    return {"session_id": str(uuid.uuid4())}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatMessage):
    """
    Handle chat messages and return stock analysis (HTTP fallback).
    Creates a new session if session_id is not provided.
    """
    try:
        result = await process_chat_message(request.message, request.session_id)
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time tool progress updates.
    Supports multiple connections per session_id (multiple tabs).
    """
    await websocket_manager.connect(websocket, session_id)
    
    try:
        # Start event processor if not already running
        websocket_manager.start_event_processor()
        
        # Wait for messages from client
        while True:
            data = await websocket.receive_json()
            
            # Handle chat message
            if data.get("type") == "chat":
                message = data.get("message", "")
                
                # Create async callback handler
                callback = WebSocketCallbackHandler(session_id)
                
                # Process message asynchronously (non-blocking, allows real-time updates)
                async def process_message():
                    try:
                        # Process the message with callbacks (async, non-blocking)
                        result = await process_chat_message(
                            message, 
                            session_id=session_id,
                            callbacks=[callback]
                        )
                        
                        # Send final response
                        await websocket_manager.send_final_response(session_id, result)
                    except Exception as e:
                        await websocket_manager.send_to_session(session_id, {
                            "type": "error",
                            "message": f"Error processing message: {str(e)}",
                            "timestamp": __import__("datetime").datetime.utcnow().isoformat()
                        })
                
                # Start processing in background (non-blocking)
                asyncio.create_task(process_message())
            
    except WebSocketDisconnect:
        await websocket_manager.disconnect(websocket, session_id)
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket_manager.disconnect(websocket, session_id)

