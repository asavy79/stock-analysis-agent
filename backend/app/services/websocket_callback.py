"""LangChain async callback handler for WebSocket events."""
from langchain_core.callbacks import AsyncCallbackHandler
from typing import Any, Dict, List, Optional
from app.services.websocket_manager import websocket_manager
from app.services.tool_descriptions import get_tool_description, get_tool_completion_message


class WebSocketCallbackHandler(AsyncCallbackHandler):
    """Async callback handler that emits WebSocket events for tool execution.
    
    Since this is async, we can send WebSocket messages directly without queuing.
    Stores tool names in a dict keyed by run_id to track tool execution.
    """
    
    def __init__(self, session_id: str):
        super().__init__()
        self.session_id = session_id
        self.tool_names: Dict[str, str] = {}  # run_id -> tool_name
    
    async def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        *,
        run_id: str,
        parent_run_id: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Called when a tool starts executing."""
        # Extract tool name from serialized dict
        tool_name = serialized.get("name", "unknown_tool")
        # Store for use in on_tool_end
        self.tool_names[run_id] = tool_name
        description = get_tool_description(tool_name)
        
        # Send WebSocket message directly (async, non-blocking)
        await websocket_manager.send_tool_start(self.session_id, tool_name, description)
    
    async def on_tool_end(
        self,
        output: str,
        *,
        run_id: str,
        parent_run_id: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Called when a tool finishes executing."""
        # Get tool name from stored dict
        tool_name = self.tool_names.pop(run_id, "unknown_tool")
        message = get_tool_completion_message(tool_name)
        
        # Send WebSocket message directly (async, non-blocking)
        await websocket_manager.send_tool_end(self.session_id, tool_name, message)
    
    async def on_tool_error(
        self,
        error: Exception,
        *,
        run_id: str,
        parent_run_id: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Called when a tool encounters an error."""
        # Get tool name from stored dict
        tool_name = self.tool_names.pop(run_id, "unknown_tool")
        error_msg = str(error)
        
        # Send WebSocket message directly (async, non-blocking)
        await websocket_manager.send_tool_error(self.session_id, tool_name, error_msg)

