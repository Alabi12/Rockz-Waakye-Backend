from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import (
    WarehouseCentralStock, WarehouseAnnexStock, 
    BranchStoreStock, BranchKitchenStock, 
    InventoryItem, Branch, InventoryMovement
)
from app.core.anomaly import detect_inventory_anomalies
from app.core.forecast import forecast_warehouse_demand
from app.core.reconcile import run_nightly_reconciliation

router = APIRouter(prefix="/analytics", tags=["Owner Dashboard"])

@router.get("/inventory/consolidated")
def get_consolidated_inventory(db: Session = Depends(get_db)):
    items = db.query(InventoryItem).all()
    result = []
    for item in items:
        # Warehouse Central
        central = db.query(WarehouseCentralStock).filter(
            WarehouseCentralStock.item_id == item.id
        ).first()
        
        # Warehouse Annex
        annex = db.query(WarehouseAnnexStock).filter(
            WarehouseAnnexStock.item_id == item.id
        ).first()
        
        # Branch Stores
        store_branches = db.query(BranchStoreStock).filter(
            BranchStoreStock.item_id == item.id
        ).all()
        total_branch_store = sum([b.quantity for b in store_branches])
        
        # Branch Kitchens
        kitchen_branches = db.query(BranchKitchenStock).filter(
            BranchKitchenStock.item_id == item.id
        ).all()
        total_branch_kitchen = sum([b.quantity for b in kitchen_branches])
        
        # Get forecast
        forecast = forecast_warehouse_demand(item.id)
        
        result.append({
            "item_name": item.name,
            "sku": item.sku,
            "warehouse_central_qty": central.quantity if central else 0,
            "warehouse_annex_qty": annex.quantity if annex else 0,
            "total_branch_store_qty": total_branch_store,
            "total_branch_kitchen_qty": total_branch_kitchen,
            "forecast_demand_7d": forecast
        })
    return result

@router.get("/inventory/locations")
def get_location_summary(db: Session = Depends(get_db)):
    """Get summary per location type"""
    locations = []
    
    # Warehouse Central
    central = db.query(WarehouseCentralStock).all()
    for c in central:
        item = db.query(InventoryItem).filter(InventoryItem.id == c.item_id).first()
        locations.append({
            "location": "Warehouse Central",
            "item": item.name if item else "Unknown",
            "quantity": c.quantity,
            "value": c.quantity * (c.avg_cost_per_unit or 0)
        })
    
    # Warehouse Annex
    annex = db.query(WarehouseAnnexStock).all()
    for a in annex:
        item = db.query(InventoryItem).filter(InventoryItem.id == a.item_id).first()
        locations.append({
            "location": "Warehouse Annex",
            "item": item.name if item else "Unknown",
            "quantity": a.quantity,
            "value": a.quantity * (a.avg_cost_per_unit or 0)
        })
    
    # Branch Stores
    stores = db.query(BranchStoreStock).all()
    for s in stores:
        item = db.query(InventoryItem).filter(InventoryItem.id == s.item_id).first()
        branch = db.query(Branch).filter(Branch.id == s.branch_id).first()
        locations.append({
            "location": f"{branch.name if branch else 'Branch'} Store",
            "item": item.name if item else "Unknown",
            "quantity": s.quantity,
            "value": s.quantity * (item.cost_per_unit if item else 0)
        })
    
    # Branch Kitchens
    kitchens = db.query(BranchKitchenStock).all()
    for k in kitchens:
        item = db.query(InventoryItem).filter(InventoryItem.id == k.item_id).first()
        branch = db.query(Branch).filter(Branch.id == k.branch_id).first()
        locations.append({
            "location": f"{branch.name if branch else 'Branch'} Kitchen",
            "item": item.name if item else "Unknown",
            "quantity": k.quantity,
            "value": k.quantity * (k.avg_cost_per_unit or 0)
        })
    
    return locations

@router.get("/alerts/anomalies")
def get_ai_anomalies(db: Session = Depends(get_db)):
    return detect_inventory_anomalies()

@router.get("/alerts/reconciliation")
def get_reconciliation_flags(db: Session = Depends(get_db)):
    return run_nightly_reconciliation()

@router.get("/movements/summary")
def get_movement_summary(db: Session = Depends(get_db)):
    """Get summary of movements by type"""
    movements = db.query(
        InventoryMovement.movement_type,
        func.count(InventoryMovement.id).label('count'),
        func.sum(InventoryMovement.quantity).label('total_quantity'),
        func.avg(InventoryMovement.quantity).label('avg_quantity')
    ).group_by(InventoryMovement.movement_type).all()
    
    return [{
        "movement_type": m.movement_type,
        "count": m.count,
        "total_quantity": m.total_quantity,
        "avg_quantity": float(m.avg_quantity) if m.avg_quantity else 0
    } for m in movements]