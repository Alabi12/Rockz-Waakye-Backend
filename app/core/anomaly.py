import numpy as np
from sklearn.ensemble import IsolationForest
from app.database import SessionLocal
from app.models import BranchStoreStock, BranchKitchenStock, InventoryItem, Branch
import traceback

def detect_inventory_anomalies():
    db = SessionLocal()
    try:
        # Check both store and kitchen stock
        store_data = db.query(BranchStoreStock).all()
        kitchen_data = db.query(BranchKitchenStock).all()
        
        # Combine data for anomaly detection
        all_stock = store_data + kitchen_data
        
        if len(all_stock) < 3:
            return []
        
        # Prepare features: [quantity, item_id]
        X = np.array([[float(d.quantity), d.item_id] for d in all_stock])
        
        if len(X) < 2:
            return []
        
        model = IsolationForest(contamination=0.1, random_state=42)
        predictions = model.fit_predict(X)
        
        alerts = []
        for i, pred in enumerate(predictions):
            if pred == -1:
                stock = all_stock[i]
                item = db.query(InventoryItem).filter(InventoryItem.id == stock.item_id).first()
                
                # Determine branch name
                branch_name = "Unknown"
                if hasattr(stock, 'branch_id'):
                    branch = db.query(Branch).filter(Branch.id == stock.branch_id).first()
                    branch_name = branch.name if branch else "Unknown"
                
                # Determine location type
                location = "Store"
                if isinstance(stock, BranchKitchenStock):
                    location = "Kitchen"
                
                alerts.append({
                    "branch_name": branch_name,
                    "location": location,
                    "item_name": item.name if item else "Unknown",
                    "current_quantity": float(stock.quantity),
                    "shrinkage_percentage": abs(float(stock.quantity)) / 100 if stock.quantity > 0 else 0,
                    "severity": "HIGH" if abs(float(stock.quantity)) < 3 else "MEDIUM",
                    "recommendation": f"Verify physical count for {item.name if item else 'item'} at {branch_name} {location}. Current stock: {float(stock.quantity)}"
                })
        
        return alerts
    except Exception as e:
        print(f"Error in anomaly detection: {e}")
        traceback.print_exc()
        return []
    finally:
        db.close()