"""FastAPI application entrypoint."""
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config import settings
from app.db.session import get_db, engine, Base

# Note: In production, use migrations instead of create_all
# if settings.app_env == "dev":
#     Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ChatOps Service Account Manager",
    description="SRE Assistant for Kubernetes service account and RBAC management",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.app_env == "dev" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy"}


@app.get("/readyz")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Readiness check endpoint.
    Verifies database connectivity and MCP server availability.
    """
    try:
        # Check database connectivity
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        
        # TODO: Add MCP server connectivity check
        
        return {"status": "ready"}
    except Exception as e:
        return {"status": "not ready", "error": str(e)}, 503


# Include routers
from app.routes import service_accounts, audit, policies, clusters, llm_config, debug, adk_web
app.include_router(service_accounts.router, prefix="/api", tags=["service-accounts"])
app.include_router(audit.router, prefix="/api", tags=["audit"])
app.include_router(policies.router, prefix="/api", tags=["policies"])
app.include_router(clusters.router, prefix="/api", tags=["clusters"])
app.include_router(llm_config.router, prefix="/api", tags=["llm-config"])
app.include_router(debug.router, prefix="/api", tags=["debug"])
app.include_router(adk_web.router, prefix="/api", tags=["adk-web"])

# Include A2A agent servers
from app.agents.a2a_servers import conversation_agent_server, rbac_agent_server, policy_agent_server

# Include A2A agent server routers
# Agents are initialized lazily via Depends(get_db) on each request
app.include_router(conversation_agent_server.app.router, prefix="/a2a/conversation_agent", tags=["a2a"])
app.include_router(rbac_agent_server.app.router, prefix="/a2a/rbac_agent", tags=["a2a"])
app.include_router(policy_agent_server.app.router, prefix="/a2a/policy_agent", tags=["a2a"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)

