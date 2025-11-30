"""MCP K8s server entrypoint."""
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import json
from pathlib import Path
from k8s_client import K8sClient
from mcp_tools import MCPTools
from agent import create_mcp_agent

app = FastAPI(title="MCP Kubernetes Server")

# Initialize Kubernetes client
kubeconfig_path = os.getenv("KUBECONFIG_PATH")
k8s_client = K8sClient(kubeconfig_path=kubeconfig_path)

# Initialize MCP tools
mcp_tools = MCPTools(k8s_client)

# Create MCP A2A agent
mcp_agent = create_mcp_agent()


# Request models
class ListNamespacesRequest(BaseModel):
    cluster_id: str


class ListResourcesRequest(BaseModel):
    cluster_id: str
    namespace: str
    kind: str


class ManifestRequest(BaseModel):
    cluster_id: str
    manifest_yaml: str


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/mcp/tools/list_namespaces")
async def list_namespaces(request: ListNamespacesRequest):
    """MCP tool: List namespaces."""
    return mcp_tools.list_namespaces(request.cluster_id)


@app.post("/mcp/tools/list_resources")
async def list_resources(request: ListResourcesRequest):
    """MCP tool: List resources."""
    return mcp_tools.list_resources(
        request.cluster_id,
        request.namespace,
        request.kind,
    )


@app.post("/mcp/tools/dry_run_manifest")
async def dry_run_manifest(request: ManifestRequest):
    """MCP tool: Dry-run apply manifest."""
    return mcp_tools.dry_run_manifest(
        request.cluster_id,
        request.manifest_yaml,
    )


@app.post("/mcp/tools/apply_manifest")
async def apply_manifest(request: ManifestRequest):
    """MCP tool: Apply manifest (privileged operation)."""
    return mcp_tools.apply_manifest(
        request.cluster_id,
        request.manifest_yaml,
    )


@app.get("/mcp/sse")
async def mcp_sse():
    """Server-Sent Events endpoint for MCP protocol."""
    async def event_generator():
        # Send initial connection event
        yield f"data: {json.dumps({'type': 'connected'})}\n\n"
        
        # Keep connection alive
        import asyncio
        while True:
            await asyncio.sleep(30)
            yield f"data: {json.dumps({'type': 'ping'})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


# A2A Protocol Endpoints
AGENT_CARD_WELL_KNOWN_PATH = "/agent-card.json"


@app.get(f"/a2a/mcp_agent{AGENT_CARD_WELL_KNOWN_PATH}")
async def get_agent_card():
    """Get the agent card for the MCP agent (A2A protocol)."""
    agent_card_path = Path(__file__).parent / "agent-card.json"
    if agent_card_path.exists():
        return FileResponse(agent_card_path, media_type="application/json")
    else:
        raise HTTPException(status_code=404, detail="Agent card not found")


@app.post("/a2a/mcp_agent/run")
async def run_mcp_agent(request: Dict[str, Any]):
    """
    Run the MCP agent via A2A protocol.
    
    Expected request format:
    {
        "message": "user message text",
        "session_id": "optional session id"
    }
    """
    try:
        from google.adk import Session
        
        message = request.get("message", "")
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Create or get session
        session_id = request.get("session_id", "default")
        # For simplicity, create a new session each time
        # In production, you'd want to manage sessions properly
        session = Session()
        session.add_user_message(message)
        
        # Run agent
        response = await mcp_agent.run(session)
        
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
            "session_id": session_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("MCP_SERVER_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)

