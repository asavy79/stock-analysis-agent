"""WebSocket connection manager for session-based real-time updates."""
from typing import Dict, Set
from fastapi import WebSocket
import json
import asyncio
import queue
from datetime import datetime


class WebSocketManager:
    """Manages WebSocket connections by session_id."""
    
    def __init__(self):
        # Map session_id to set of WebSocket connections (multiple tabs)
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.lock = asyncio.Lock()
        # Event queue for processing callback events
        self.event_queue: queue.Queue = queue.Queue()
        # Task for processing events
        self._event_processor_task: asyncio.Task | None = None
    
    def start_event_processor(self):
        """Start the async task that processes events from the queue."""
        if self._event_processor_task is None or self._event_processor_task.done():
            self._event_processor_task = asyncio.create_task(self._process_events())
    
    async def _process_events(self):
        """Process events from the queue and send WebSocket messages."""
        while True:
            try:
                # Get event from queue (with timeout to allow checking if task is cancelled)
                try:
                    event = self.event_queue.get(timeout=0.1)
                except queue.Empty:
                    await asyncio.sleep(0.01)
                    continue
                
                event_type = event.get("type")
                session_id = event.get("session_id")
                tool_name = event.get("tool_name")
                message = event.get("message")
                
                if event_type == "tool_start":
                    await self.send_tool_start(session_id, tool_name, message)
                elif event_type == "tool_end":
                    await self.send_tool_end(session_id, tool_name, message)
                elif event_type == "tool_error":
                    await self.send_tool_error(session_id, tool_name, message)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log error but continue processing
                print(f"Error processing event: {e}")
                continue
    
    async def connect(self, websocket: WebSocket, session_id: str):
        """Register a WebSocket connection for a session."""
        await websocket.accept()
        
        async with self.lock:
            if session_id not in self.active_connections:
                self.active_connections[session_id] = set()
            self.active_connections[session_id].add(websocket)
    
    async def disconnect(self, websocket: WebSocket, session_id: str):
        """Remove a WebSocket connection for a session."""
        async with self.lock:
            if session_id in self.active_connections:
                self.active_connections[session_id].discard(websocket)
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
    
    async def send_to_session(self, session_id: str, message: dict):
        """Send a message to all WebSocket connections for a session."""
        if session_id not in self.active_connections:
            return
        
        # Create a copy of the set to avoid modification during iteration
        connections = self.active_connections[session_id].copy()
        
        # Send to all connections (multiple tabs)
        disconnected = set()
        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                # Connection is dead, mark for removal
                disconnected.add(websocket)
        
        # Clean up disconnected connections
        if disconnected:
            async with self.lock:
                if session_id in self.active_connections:
                    self.active_connections[session_id] -= disconnected
                    if not self.active_connections[session_id]:
                        del self.active_connections[session_id]
    
    async def send_tool_start(self, session_id: str, tool_name: str, description: str):
        """Send tool start event."""
        await self.send_to_session(session_id, {
            "type": "tool_start",
            "tool": tool_name,
            "message": description,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def send_tool_end(self, session_id: str, tool_name: str, message: str):
        """Send tool end event."""
        await self.send_to_session(session_id, {
            "type": "tool_end",
            "tool": tool_name,
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def send_tool_error(self, session_id: str, tool_name: str, error: str):
        """Send tool error event."""
        await self.send_to_session(session_id, {
            "type": "tool_error",
            "tool": tool_name,
            "message": f"Error: {error}",
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def send_final_response(self, session_id: str, response: dict):
        """Send final response."""
        await self.send_to_session(session_id, {
            "type": "final_response",
            "data": response,
            "timestamp": datetime.utcnow().isoformat()
        })


# Global instance
websocket_manager = WebSocketManager()

