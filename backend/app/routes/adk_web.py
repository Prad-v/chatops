"""ADK web interface routes."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.agents.agent_config import create_root_agent
import os
import subprocess
import tempfile
import json

router = APIRouter()


@router.get("/adk/web")
async def adk_web_interface(
    request: Request,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """
    Serve ADK web interface.
    
    This endpoint provides access to the ADK web UI for debugging and testing agents.
    """
    # For now, return a simple HTML page that explains how to use ADK web
    # In production, you might want to proxy to ADK's web server or embed it
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>ADK Web Interface</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .info { background: #f0f0f0; padding: 20px; border-radius: 5px; }
            code { background: #e0e0e0; padding: 2px 6px; border-radius: 3px; }
        </style>
    </head>
    <body>
        <h1>Google ADK Web Interface</h1>
        <div class="info">
            <p>The ADK web interface provides a debugging and testing environment for agents.</p>
            <p>To use the ADK web interface, run:</p>
            <pre><code>adk web --port 8000</code></pre>
            <p>Or access it programmatically through the ADK API.</p>
            <p>Agents are configured in <code>backend/app/agents/agent_config.py</code></p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/adk/agents")
async def list_agents(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List available ADK agents."""
    agents = [
        {
            "name": "conversation_agent",
            "description": "Collects requirements and asks structured questions",
        },
        {
            "name": "rbac_agent",
            "description": "Generates Kubernetes RBAC manifests",
        },
        {
            "name": "policy_agent",
            "description": "Enforces policies and validates least-privilege",
        },
        {
            "name": "root_agent",
            "description": "Orchestrates the multi-agent workflow",
        },
    ]
    return {"agents": agents}

