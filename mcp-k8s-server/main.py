"""MCP K8s server entrypoint."""
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import json
from k8s_client import K8sClient
from mcp_tools import MCPTools

app = FastAPI(title="MCP Kubernetes Server")

# Initialize Kubernetes client
kubeconfig_path = os.getenv("KUBECONFIG_PATH")
k8s_client = K8sClient(kubeconfig_path=kubeconfig_path)

# Initialize MCP tools
mcp_tools = MCPTools(k8s_client)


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


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("MCP_SERVER_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)

