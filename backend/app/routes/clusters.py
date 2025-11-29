"""Cluster configuration routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.schemas.cluster import ClusterConfigCreate, ClusterConfigResponse, ClusterConfigUpdate
from app.models.cluster_config import ClusterConfig

router = APIRouter()


@router.get("/clusters", response_model=List[ClusterConfigResponse])
async def list_clusters(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all cluster configurations."""
    clusters = db.query(ClusterConfig).all()
    return clusters


@router.post("/clusters", response_model=ClusterConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_cluster(
    cluster_data: ClusterConfigCreate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Create a new cluster configuration."""
    # Check if cluster with same name exists
    existing = db.query(ClusterConfig).filter(ClusterConfig.name == cluster_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cluster with name '{cluster_data.name}' already exists",
        )
    
    cluster = ClusterConfig(**cluster_data.dict())
    db.add(cluster)
    db.commit()
    db.refresh(cluster)
    
    return cluster


@router.get("/clusters/{cluster_id}", response_model=ClusterConfigResponse)
async def get_cluster(
    cluster_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get a cluster configuration by ID."""
    cluster = db.query(ClusterConfig).filter(ClusterConfig.id == cluster_id).first()
    
    if not cluster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster {cluster_id} not found",
        )
    
    return cluster


@router.put("/clusters/{cluster_id}", response_model=ClusterConfigResponse)
async def update_cluster(
    cluster_id: int,
    cluster_update: ClusterConfigUpdate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Update a cluster configuration."""
    cluster = db.query(ClusterConfig).filter(ClusterConfig.id == cluster_id).first()
    
    if not cluster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster {cluster_id} not found",
        )
    
    # Update fields
    update_data = cluster_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(cluster, key, value)
    
    db.commit()
    db.refresh(cluster)
    
    return cluster


@router.delete("/clusters/{cluster_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cluster(
    cluster_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete a cluster configuration."""
    cluster = db.query(ClusterConfig).filter(ClusterConfig.id == cluster_id).first()
    
    if not cluster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster {cluster_id} not found",
        )
    
    db.delete(cluster)
    db.commit()
    
    return None

