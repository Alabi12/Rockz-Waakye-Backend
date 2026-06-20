from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models import (
    Warehouse, WarehouseStock, WarehouseTransfer,
    User, InventoryItem, UserActivity
)
from app.dependencies import (
    get_current_user, get_current_superuser,
    has_permission, get_branch_user
)

router = APIRouter(prefix="/warehouse", tags=["Warehouse Management"])

class WarehouseCreate(BaseModel):
    name: str
    code: str
    location: str
    warehouse_type: str
    capacity: Optional[float] = None
    manager_id: Optional[int] = None

class WarehouseUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    warehouse_type: Optional[str] = None
    capacity: Optional[float] = None
    manager_id: Optional[int] = None
    is_active: Optional[bool] = None

class WarehouseResponse(BaseModel):
    id: int
    name: str
    code: str
    location: str
    warehouse_type: str
    capacity: Optional[float]
    is_active: bool
    manager_name: Optional[str]
    total_items: int
    total_quantity: float

class StockAdjustmentRequest(BaseModel):
    item_id: int
    quantity: float
    min_threshold: Optional[float] = None
    max_threshold: Optional[float] = None
    cost_per_unit: Optional[float] = None

class TransferRequest(BaseModel):
    from_warehouse_id: Optional[int] = None
    to_warehouse_id: Optional[int] = None
    to_branch_id: Optional[int] = None
    item_id: int
    quantity: float
    notes: Optional[str] = None

@router.post("/", response_model=WarehouseResponse)
def create_warehouse(
    warehouse_data: WarehouseCreate,
    current_user: User = Depends(get_current_superuser),
    db: Session = Depends(get_db)
):
    """Create a new warehouse (Admin only)"""
    existing = db.query(Warehouse).filter(
        (Warehouse.name == warehouse_data.name) | (Warehouse.code == warehouse_data.code)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Warehouse name or code already exists"
        )
    
    warehouse = Warehouse(**warehouse_data.dict())
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    
    return get_warehouse_response(warehouse, db)

@router.get("/", response_model=List[WarehouseResponse])
def get_warehouses(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all warehouses"""
    warehouses = db.query(Warehouse).offset(skip).limit(limit).all()
    return [get_warehouse_response(w, db) for w in warehouses]

@router.get("/{warehouse_id}", response_model=WarehouseResponse)
def get_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific warehouse"""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found"
        )
    return get_warehouse_response(warehouse, db)

@router.get("/{warehouse_id}/stock")
def get_warehouse_stock(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get stock for a specific warehouse"""
    stock = db.query(WarehouseStock).filter(
        WarehouseStock.warehouse_id == warehouse_id
    ).all()
    
    result = []
    for s in stock:
        item = db.query(InventoryItem).filter(InventoryItem.id == s.item_id).first()
        result.append({
            "item_id": s.item_id,
            "item_name": item.name if item else "Unknown",
            "sku": item.sku if item else None,
            "quantity": s.quantity,
            "min_threshold": s.min_threshold,
            "max_threshold": s.max_threshold,
            "avg_cost_per_unit": s.avg_cost_per_unit,
            "total_value": s.quantity * s.avg_cost_per_unit
        })
    return result

@router.post("/{warehouse_id}/stock")
def adjust_warehouse_stock(
    warehouse_id: int,
    adjustment: StockAdjustmentRequest,
    current_user: User = Depends(has_permission("manage_inventory")),
    db: Session = Depends(get_db)
):
    """Adjust warehouse stock levels"""
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found"
        )
    
    stock = db.query(WarehouseStock).filter(
        WarehouseStock.warehouse_id == warehouse_id,
        WarehouseStock.item_id == adjustment.item_id
    ).first()
    
    if not stock:
        stock = WarehouseStock(
            warehouse_id=warehouse_id,
            item_id=adjustment.item_id
        )
        db.add(stock)
    
    stock.quantity = adjustment.quantity
    if adjustment.min_threshold is not None:
        stock.min_threshold = adjustment.min_threshold
    if adjustment.max_threshold is not None:
        stock.max_threshold = adjustment.max_threshold
    if adjustment.cost_per_unit is not None:
        stock.avg_cost_per_unit = adjustment.cost_per_unit
    
    db.commit()
    
    return {
        "message": "Stock updated successfully",
        "item_id": adjustment.item_id,
        "quantity": stock.quantity
    }

@router.post("/transfer")
def create_transfer(
    transfer: TransferRequest,
    current_user: User = Depends(has_permission("manage_inventory")),
    db: Session = Depends(get_db)
):
    """Create a warehouse transfer"""
    # Validate transfer
    if not transfer.from_warehouse_id and not transfer.to_warehouse_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must specify source or destination"
        )
    
    # Check source stock
    if transfer.from_warehouse_id:
        source_stock = db.query(WarehouseStock).filter(
            WarehouseStock.warehouse_id == transfer.from_warehouse_id,
            WarehouseStock.item_id == transfer.item_id
        ).first()
        
        if not source_stock or source_stock.quantity < transfer.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient stock at source warehouse"
            )
    
    # Create transfer record
    transfer_record = WarehouseTransfer(
        from_warehouse_id=transfer.from_warehouse_id,
        to_warehouse_id=transfer.to_warehouse_id,
        to_branch_id=transfer.to_branch_id,
        item_id=transfer.item_id,
        quantity=transfer.quantity,
        created_by=current_user.id,
        notes=transfer.notes,
        status="PENDING"
    )
    db.add(transfer_record)
    
    # If source and destination are both warehouses, update stock
    if transfer.from_warehouse_id and transfer.to_warehouse_id:
        # Deduct from source
        source = db.query(WarehouseStock).filter(
            WarehouseStock.warehouse_id == transfer.from_warehouse_id,
            WarehouseStock.item_id == transfer.item_id
        ).first()
        if source:
            source.quantity -= transfer.quantity
        
        # Add to destination
        dest = db.query(WarehouseStock).filter(
            WarehouseStock.warehouse_id == transfer.to_warehouse_id,
            WarehouseStock.item_id == transfer.item_id
        ).first()
        if not dest:
            dest = WarehouseStock(
                warehouse_id=transfer.to_warehouse_id,
                item_id=transfer.item_id,
                quantity=0
            )
            db.add(dest)
        dest.quantity += transfer.quantity
        
        transfer_record.status = "COMPLETED"
        transfer_record.completed_at = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Transfer created successfully",
        "transfer_id": transfer_record.id,
        "status": transfer_record.status
    }

@router.get("/transfers")
def get_transfers(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get warehouse transfers"""
    query = db.query(WarehouseTransfer)
    if status:
        query = query.filter(WarehouseTransfer.status == status)
    transfers = query.offset(skip).limit(limit).all()
    
    result = []
    for t in transfers:
        item = db.query(InventoryItem).filter(InventoryItem.id == t.item_id).first()
        from_warehouse = db.query(Warehouse).filter(Warehouse.id == t.from_warehouse_id).first()
        to_warehouse = db.query(Warehouse).filter(Warehouse.id == t.to_warehouse_id).first()
        created_user = db.query(User).filter(User.id == t.created_by).first()
        
        result.append({
            "id": t.id,
            "item": item.name if item else "Unknown",
            "quantity": t.quantity,
            "from_warehouse": from_warehouse.name if from_warehouse else "N/A",
            "to_warehouse": to_warehouse.name if to_warehouse else "N/A",
            "status": t.status,
            "created_by": created_user.full_name if created_user else "Unknown",
            "transfer_date": t.transfer_date,
            "notes": t.notes
        })
    return result

def get_warehouse_response(warehouse: Warehouse, db: Session) -> WarehouseResponse:
    """Helper to create warehouse response"""
    stock_items = db.query(WarehouseStock).filter(
        WarehouseStock.warehouse_id == warehouse.id
    ).all()
    
    total_items = len(stock_items)
    total_quantity = sum([s.quantity for s in stock_items])
    
    manager = db.query(User).filter(User.id == warehouse.manager_id).first()
    
    return WarehouseResponse(
        id=warehouse.id,
        name=warehouse.name,
        code=warehouse.code,
        location=warehouse.location,
        warehouse_type=warehouse.warehouse_type,
        capacity=warehouse.capacity,
        is_active=warehouse.is_active,
        manager_name=manager.full_name if manager else None,
        total_items=total_items,
        total_quantity=total_quantity
    )