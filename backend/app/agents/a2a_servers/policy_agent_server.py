"""A2A server for Policy Agent."""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from typing import Dict, Any
from pathlib import Path
from sqlalchemy.orm import Session
from app.agents.agent_config import create_policy_agent
from app.db.session import get_db
from google.adk import Session as ADKSession

app = FastAPI(title="Policy Agent A2A Server")

AGENT_CARD_WELL_KNOWN_PATH = "/agent-card.json"


def get_agent(db: Session = Depends(get_db)):
    """Get or create policy agent with database session."""
    return create_policy_agent(db)


@app.get(AGENT_CARD_WELL_KNOWN_PATH)
async def get_agent_card():
    """Get the agent card for the policy agent (A2A protocol)."""
    agent_card_path = Path(__file__).parent.parent / "agent_cards" / "policy_agent-card.json"
    if agent_card_path.exists():
        return FileResponse(agent_card_path, media_type="application/json")
    else:
        raise HTTPException(status_code=404, detail="Agent card not found")


@app.post("/run")
async def run_policy_agent(
    request: Dict[str, Any],
    agent = Depends(get_agent)
):
    """
    Run the policy agent via A2A protocol.
    
    Expected request format:
    {
        "message": "user message text",
        "session_id": "optional session id"
    }
    """
    try:
        message = request.get("message", "")
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Create session
        session = ADKSession()
        session.add_user_message(message)
        
        # Run agent
        response = await agent.run(session)
        
        # Extract response messages and tool results
        result_messages = []
        tool_results = {}
        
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
            
            # Extract tool call results
            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                for tool_call in msg.tool_calls:
                    if hasattr(tool_call, 'name') and hasattr(tool_call, 'result'):
                        tool_results[tool_call.name] = tool_call.result
        
        return {
            "messages": result_messages,
            "tool_results": tool_results,
            "session_id": request.get("session_id", "default")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")

