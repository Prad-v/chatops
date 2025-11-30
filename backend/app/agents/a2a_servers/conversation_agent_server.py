"""A2A server for Conversation Agent."""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse, JSONResponse
from typing import Dict, Any
from pathlib import Path
from sqlalchemy.orm import Session
from app.agents.agent_config import create_conversation_agent
from app.db.session import get_db
from google.adk import Session as ADKSession

app = FastAPI(title="Conversation Agent A2A Server")

AGENT_CARD_WELL_KNOWN_PATH = "/agent-card.json"


def get_agent(db: Session = Depends(get_db)):
    """Get or create conversation agent with database session."""
    return create_conversation_agent(db)


@app.get(AGENT_CARD_WELL_KNOWN_PATH)
async def get_agent_card():
    """Get the agent card for the conversation agent (A2A protocol)."""
    agent_card_path = Path(__file__).parent.parent / "agent_cards" / "conversation_agent-card.json"
    if agent_card_path.exists():
        return FileResponse(agent_card_path, media_type="application/json")
    else:
        raise HTTPException(status_code=404, detail="Agent card not found")


@app.post("/run")
async def run_conversation_agent(
    request: Dict[str, Any],
    agent = Depends(get_agent)
):
    """
    Run the conversation agent via A2A protocol.
    
    Expected request format:
    {
        "message": "user message text",
        "session_id": "optional session id",
        "conversation_history": [{"role": "user", "content": "..."}, ...]
    }
    """
    try:
        message = request.get("message", "")
        conversation_history = request.get("conversation_history", [])
        
        if not message and not conversation_history:
            raise HTTPException(status_code=400, detail="Message or conversation_history is required")
        
        # Create session and add conversation history
        session = ADKSession()
        for msg in conversation_history:
            if msg.get("role") == "user":
                session.add_user_message(msg.get("content", ""))
            elif msg.get("role") == "assistant":
                session.add_assistant_message(msg.get("content", ""))
        
        # Add current message if provided
        if message:
            session.add_user_message(message)
        
        # Run agent
        response = await agent.run(session)
        
        # Extract response messages
        result_messages = []
        for msg in response.messages:
            if hasattr(msg, 'role') and hasattr(msg, 'content'):
                result_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            elif hasattr(msg, 'content'):
                result_messages.append({
                    "role": "assistant",
                    "content": msg.content
                })
        
        return {
            "messages": result_messages,
            "session_id": request.get("session_id", "default")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")

