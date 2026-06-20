from app.database import SessionLocal
from app.models import (
    InventoryMovement, BranchStoreStock, BranchKitchenStock,
    WarehouseCentralStock, WarehouseAnnexStock,
    Branch, InventoryItem
)
from sqlalchemy import func
from datetime import datetime, timedelta
import traceback

def run_nightly_reconciliation():
    db = SessionLocal()
    try:
        today = datetime.utcnow().date()
        yesterday = today - timedelta(days=1)
        alerts = []
        
        # Check all branches
        branches = db.query(Branch).all()
        for branch in branches:
            # Check store stock
            store_stocks = db.query(BranchStoreStock).filter(
                BranchStoreStock.branch_id == branch.id
            ).all()
            
            for stock in store_stocks:
                # Use .value to get the string representation
                sales = db.query(func.sum(InventoryMovement.quantity)).filter(
                    InventoryMovement.branch_id == branch.id,
                    InventoryMovement.item_id == stock.item_id,
                    InventoryMovement.movement_type == 'KITCHEN_TO_SALES',  # Use string directly
                    func.date(InventoryMovement.timestamp) == yesterday
                ).scalar() or 0
                
                received = db.query(func.sum(InventoryMovement.quantity)).filter(
                    InventoryMovement.branch_id == branch.id,
                    InventoryMovement.item_id == stock.item_id,
                    InventoryMovement.movement_type == 'ANNEX_TO_BRANCH_STORE',  # Use string directly
                    func.date(InventoryMovement.timestamp) == yesterday
                ).scalar() or 0

                item = db.query(InventoryItem).filter(InventoryItem.id == stock.item_id).first()
                
                # If sales are significantly more than received, flag shrinkage
                if received > 0 and sales > (received * 1.5):
                    alerts.append({
                        "branch": branch.name,
                        "location": "Store",
                        "item": item.name if item else "Unknown",
                        "variance": float(sales - received),
                        "message": f"Sales ({int(sales)}) > Received ({int(received)}) by {int(sales - received)} units in store."
                    })
            
            # Check kitchen stock
            kitchen_stocks = db.query(BranchKitchenStock).filter(
                BranchKitchenStock.branch_id == branch.id
            ).all()
            
            for stock in kitchen_stocks:
                # Check if kitchen stock is running low
                if stock.quantity < 5 and stock.quantity > 0:
                    item = db.query(InventoryItem).filter(InventoryItem.id == stock.item_id).first()
                    alerts.append({
                        "branch": branch.name,
                        "location": "Kitchen",
                        "item": item.name if item else "Unknown",
                        "variance": 0,
                        "message": f"Kitchen stock for {item.name if item else 'item'} is low: {float(stock.quantity)} units remaining."
                    })
        
        return alerts
    except Exception as e:
        print(f"Error in reconciliation: {e}")
        traceback.print_exc()
        return []
    finally:
        db.close()