"""Service layer for agent interactions."""
import uuid
from typing import Optional, List
from agents.stock_agent import agent, Context


async def process_chat_message(
    message: str, 
    session_id: str | None = None,
    callbacks: Optional[List] = None
) -> dict:
    """
    Process a chat message through the stock analysis agent (async).
    
    Args:
        message: User's message/question
        session_id: Optional session ID for conversation continuity
        callbacks: Optional list of async callback handlers for real-time updates
        
    Returns:
        Dictionary containing formatted response and session_id
    """
    # Generate or use existing session_id
    session_id = session_id or str(uuid.uuid4())
    
    # Create thread config for conversation continuity
    config = {"configurable": {"thread_id": session_id}}
    
    # Add callbacks to config if provided
    if callbacks:
        config["callbacks"] = callbacks
    
    # Invoke the agent asynchronously (non-blocking)
    response = await agent.ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config=config,
        context=Context(user_id=session_id)
    )
    
    # Extract structured response
    structured = response.get('structured_response', {})
    
    # Format the response similar to the original print format
    analysis_text = structured.analysis if hasattr(structured, 'analysis') else ""
    
    # Build formatted response with markdown
    formatted_analysis = f"📊 **ANALYSIS:**\n\n{analysis_text}"
    
    if hasattr(structured, 'current_price') and structured.current_price:
        formatted_analysis += f"\n\n💰 **Current Price:** {structured.current_price}"
    
    if hasattr(structured, 'key_metrics') and structured.key_metrics:
        formatted_analysis += f"\n\n📈 **Key Metrics:** {structured.key_metrics}"
    
    return {
        "analysis": formatted_analysis,
        "current_price": structured.current_price if hasattr(structured, 'current_price') else None,
        "key_metrics": structured.key_metrics if hasattr(structured, 'key_metrics') else None,
        "session_id": session_id
    }

