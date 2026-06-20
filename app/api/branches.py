from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime  # <-- ADD THIS IMPORT

from app.database import get_db
from app.models import Branch, User, UserActivity, BranchStoreStock, BranchKitchenStock
from app.dependencies import get_current_superuser, get_current_user

router = APIRouter(prefix="/branches", tags=["Branch Management"])

# ============ PYDANTIC MODELS ============

class BranchCreate(BaseModel):
    name: str
    location: str
    branch_type: str = "both"  # retail, kitchen, both
    has_store: bool = True
    has_kitchen: bool = True
    manager_id: Optional[int] = None

class BranchUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    branch_type: Optional[str] = None
    has_store: Optional[bool] = None
    has_kitchen: Optional[bool] = None
    manager_id: Optional[int] = None
    is_active: Optional[bool] = None

class BranchResponse(BaseModel):
    id: int
    name: str
    location: str
    branch_type: str
    has_store: bool
    has_kitchen: bool
    is_active: bool
    manager_name: Optional[str]
    store_stock_count: int
    kitchen_stock_count: int
    created_at: datetime

# ============ HELPER FUNCTIONS ============

def get_branch_response(branch: Branch, db: Session) -> BranchResponse:
    """Helper to create branch response with counts"""
    store_count = db.query(BranchStoreStock).filter(
        BranchStoreStock.branch_id == branch.id
    ).count()
    
    kitchen_count = db.query(BranchKitchenStock).filter(
        BranchKitchenStock.branch_id == branch.id
    ).count()
    
    manager = db.query(User).filter(User.id == branch.manager_id).first()
    
    return BranchResponse(
        id=branch.id,
        name=branch.name,
        location=branch.location,
        branch_type=branch.branch_type,
        has_store=branch.has_store,
        has_kitchen=branch.has_kitchen,
        is_active=branch.is_active,
        manager_name=manager.full_name if manager else None,
        store_stock_count=store_count,
        kitchen_stock_count=kitchen_count,
        created_at=branch.created_at
    )

# ============ ENDPOINTS ============

@router.post("/", response_model=BranchResponse)
def create_branch(
    branch_data: BranchCreate,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Create a new branch (Admin only)"""
    existing = db.query(Branch).filter(Branch.name == branch_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Branch name already exists"
        )
    
    branch = Branch(**branch_data.dict())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    
    # Log activity
    activity = UserActivity(
        user_id=current_user.id,
        action="create_branch",
        resource_type="branch",
        resource_id=branch.id,
        details=f"Created branch {branch.name}"
    )
    db.add(activity)
    db.commit()
    
    return get_branch_response(branch, db)

@router.get("/", response_model=List[BranchResponse])
def get_branches(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all branches"""
    branches = db.query(Branch).offset(skip).limit(limit).all()
    return [get_branch_response(b, db) for b in branches]

@router.get("/{branch_id}", response_model=BranchResponse)
def get_branch(
    branch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific branch"""
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch not found"
        )
    return get_branch_response(branch, db)

@router.put("/{branch_id}", response_model=BranchResponse)
def update_branch(
    branch_id: int,
    branch_data: BranchUpdate,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Update a branch (Admin only)"""
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch not found"
        )
    
    for field, value in branch_data.dict(exclude_unset=True).items():
        setattr(branch, field, value)
    
    branch.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(branch)
    return get_branch_response(branch, db)

@router.delete("/{branch_id}")
def delete_branch(
    branch_id: int,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Delete a branch (Admin only)"""
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branch not found"
        )
    
    db.delete(branch)
    db.commit()
    return {"message": "Branch deleted successfully"}