"""
Inventory Movement Service - Handles all inventory movements across the supply chain
"""

from sqlalchemy.orm import Session
from app.models import (
    InventoryItem, WarehouseCentralStock, WarehouseAnnexStock,
    BranchStoreStock, BranchKitchenStock, InventoryMovement,
    MovementType, LocationType, Branch
)
from datetime import datetime
from typing import Dict, Optional, Tuple

class InventoryService:
    """Service to handle all inventory movements"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_stock(self, location_type: str, location_id: int = None, item_id: int = None):
        """Get current stock at any location"""
        if location_type == LocationType.WAREHOUSE_CENTRAL:
            query = self.db.query(WarehouseCentralStock)
        elif location_type == LocationType.WAREHOUSE_ANNEX:
            query = self.db.query(WarehouseAnnexStock)
        elif location_type == LocationType.BRANCH_STORE:
            query = self.db.query(BranchStoreStock).filter(BranchStoreStock.branch_id == location_id)
        elif location_type == LocationType.BRANCH_KITCHEN:
            query = self.db.query(BranchKitchenStock).filter(BranchKitchenStock.branch_id == location_id)
        else:
            return None
        
        if item_id:
            query = query.filter(WarehouseCentralStock.item_id == item_id)
        
        return query.all()
    
    def transfer_central_to_annex(self, item_id: int, quantity: float, cost_per_unit: float = 0.0, 
                                   notes: str = "") -> InventoryMovement:
        """Movement 1: Warehouse Central → Warehouse Annex"""
        
        # Check central stock
        central = self.db.query(WarehouseCentralStock).filter(
            WarehouseCentralStock.item_id == item_id
        ).first()
        
        if not central or central.quantity < quantity:
            raise ValueError(f"Insufficient stock in Warehouse Central. Available: {central.quantity if central else 0}")
        
        # Deduct from central
        central.quantity -= quantity
        central.last_updated = datetime.utcnow()
        
        # Add to annex
        annex = self.db.query(WarehouseAnnexStock).filter(
            WarehouseAnnexStock.item_id == item_id
        ).first()
        
        if not annex:
            annex = WarehouseAnnexStock(item_id=item_id, quantity=0)
            self.db.add(annex)
        
        annex.quantity += quantity
        annex.avg_cost_per_unit = cost_per_unit if cost_per_unit > 0 else central.avg_cost_per_unit
        annex.last_updated = datetime.utcnow()
        
        # Create movement record
        movement = InventoryMovement(
            item_id=item_id,
            from_location_type=LocationType.WAREHOUSE_CENTRAL,
            to_location_type=LocationType.WAREHOUSE_ANNEX,
            quantity=quantity,
            movement_type=MovementType.CENTRAL_TO_ANNEX,
            cost_per_unit=cost_per_unit,
            total_cost=quantity * cost_per_unit,
            timestamp=datetime.utcnow(),
            uploaded_by="System",
            approval_status="APPROVED",
            notes=notes
        )
        self.db.add(movement)
        self.db.commit()
        
        return movement
    
    def transfer_annex_to_branch_store(self, branch_id: int, item_id: int, quantity: float, 
                                        cost_per_unit: float = 0.0, notes: str = "") -> InventoryMovement:
        """Movement 2: Warehouse Annex → Branch Store"""
        
        # Check annex stock
        annex = self.db.query(WarehouseAnnexStock).filter(
            WarehouseAnnexStock.item_id == item_id
        ).first()
        
        if not annex or annex.quantity < quantity:
            raise ValueError(f"Insufficient stock in Warehouse Annex. Available: {annex.quantity if annex else 0}")
        
        # Deduct from annex
        annex.quantity -= quantity
        annex.last_updated = datetime.utcnow()
        
        # Add to branch store
        branch_store = self.db.query(BranchStoreStock).filter(
            BranchStoreStock.branch_id == branch_id,
            BranchStoreStock.item_id == item_id
        ).first()
        
        if not branch_store:
            branch_store = BranchStoreStock(branch_id=branch_id, item_id=item_id, quantity=0)
            self.db.add(branch_store)
        
        branch_store.quantity += quantity
        branch_store.last_updated = datetime.utcnow()
        
        # Create movement record
        movement = InventoryMovement(
            item_id=item_id,
            branch_id=branch_id,
            from_location_type=LocationType.WAREHOUSE_ANNEX,
            to_location_type=LocationType.BRANCH_STORE,
            to_location_id=branch_id,
            quantity=quantity,
            movement_type=MovementType.ANNEX_TO_BRANCH_STORE,
            cost_per_unit=cost_per_unit,
            total_cost=quantity * cost_per_unit,
            timestamp=datetime.utcnow(),
            uploaded_by="System",
            approval_status="APPROVED",
            notes=notes
        )
        self.db.add(movement)
        self.db.commit()
        
        return movement
    
    def transfer_branch_store_to_kitchen(self, branch_id: int, item_id: int, quantity: float, 
                                         notes: str = "") -> InventoryMovement:
        """Movement 3: Branch Store → Branch Kitchen (for production)"""
        
        # Check branch store stock
        store = self.db.query(BranchStoreStock).filter(
            BranchStoreStock.branch_id == branch_id,
            BranchStoreStock.item_id == item_id
        ).first()
        
        if not store or store.quantity < quantity:
            raise ValueError(f"Insufficient stock in Branch Store. Available: {store.quantity if store else 0}")
        
        # Deduct from store
        store.quantity -= quantity
        store.last_updated = datetime.utcnow()
        
        # Add to kitchen
        kitchen = self.db.query(BranchKitchenStock).filter(
            BranchKitchenStock.branch_id == branch_id,
            BranchKitchenStock.item_id == item_id
        ).first()
        
        if not kitchen:
            kitchen = BranchKitchenStock(branch_id=branch_id, item_id=item_id, quantity=0)
            self.db.add(kitchen)
        
        kitchen.quantity += quantity
        kitchen.last_updated = datetime.utcnow()
        
        # Create movement record
        movement = InventoryMovement(
            item_id=item_id,
            branch_id=branch_id,
            from_location_type=LocationType.BRANCH_STORE,
            from_location_id=branch_id,
            to_location_type=LocationType.BRANCH_KITCHEN,
            to_location_id=branch_id,
            quantity=quantity,
            movement_type=MovementType.BRANCH_STORE_TO_KITCHEN,
            cost_per_unit=0.0,  # Cost transferred from store
            total_cost=0.0,
            timestamp=datetime.utcnow(),
            uploaded_by="System",
            approval_status="APPROVED",
            notes=notes
        )
        self.db.add(movement)
        self.db.commit()
        
        return movement
    
    def record_sales(self, branch_id: int, item_id: int, quantity: float, 
                     selling_price: float = 0.0, notes: str = "") -> InventoryMovement:
        """Movement 4: Branch Kitchen → Sales (Production/Sold)"""
        
        # Check kitchen stock
        kitchen = self.db.query(BranchKitchenStock).filter(
            BranchKitchenStock.branch_id == branch_id,
            BranchKitchenStock.item_id == item_id
        ).first()
        
        if not kitchen or kitchen.quantity < quantity:
            raise ValueError(f"Insufficient stock in Branch Kitchen. Available: {kitchen.quantity if kitchen else 0}")
        
        # Deduct from kitchen
        kitchen.quantity -= quantity
        kitchen.last_updated = datetime.utcnow()
        
        # Create movement record
        movement = InventoryMovement(
            item_id=item_id,
            branch_id=branch_id,
            from_location_type=LocationType.BRANCH_KITCHEN,
            from_location_id=branch_id,
            to_location_type=LocationType.PRODUCTION,
            quantity=quantity,
            movement_type=MovementType.KITCHEN_TO_SALES,
            cost_per_unit=kitchen.avg_cost_per_unit if hasattr(kitchen, 'avg_cost_per_unit') else 0.0,
            total_cost=quantity * (kitchen.avg_cost_per_unit if hasattr(kitchen, 'avg_cost_per_unit') else 0.0),
            timestamp=datetime.utcnow(),
            uploaded_by="System",
            approval_status="APPROVED",
            notes=notes
        )
        self.db.add(movement)
        self.db.commit()
        
        return movement
    
    def get_full_inventory_trail(self, item_id: int, branch_id: int = None) -> list:
        """Get complete inventory movement trail for an item"""
        query = self.db.query(InventoryMovement).filter(
            InventoryMovement.item_id == item_id
        )
        
        if branch_id:
            query = query.filter(InventoryMovement.branch_id == branch_id)
        
        return query.order_by(InventoryMovement.timestamp.desc()).all()
    
    def get_inventory_summary(self) -> Dict:
        """Get summary of all inventory across all locations"""
        summary = {
            "warehouse_central": {},
            "warehouse_annex": {},
            "branch_stores": {},
            "branch_kitchens": {}
        }
        
        # Central
        central = self.db.query(WarehouseCentralStock).all()
        for c in central:
            item = self.db.query(InventoryItem).filter(InventoryItem.id == c.item_id).first()
            summary["warehouse_central"][item.name if item else str(c.item_id)] = c.quantity
        
        # Annex
        annex = self.db.query(WarehouseAnnexStock).all()
        for a in annex:
            item = self.db.query(InventoryItem).filter(InventoryItem.id == a.item_id).first()
            summary["warehouse_annex"][item.name if item else str(a.item_id)] = a.quantity
        
        # Branches
        branches = self.db.query(Branch).all()
        for branch in branches:
            summary["branch_stores"][branch.name] = {}
            summary["branch_kitchens"][branch.name] = {}
            
            stores = self.db.query(BranchStoreStock).filter(
                BranchStoreStock.branch_id == branch.id
            ).all()
            for s in stores:
                item = self.db.query(InventoryItem).filter(InventoryItem.id == s.item_id).first()
                summary["branch_stores"][branch.name][item.name if item else str(s.item_id)] = s.quantity
            
            kitchens = self.db.query(BranchKitchenStock).filter(
                BranchKitchenStock.branch_id == branch.id
            ).all()
            for k in kitchens:
                item = self.db.query(InventoryItem).filter(InventoryItem.id == k.item_id).first()
                summary["branch_kitchens"][branch.name][item.name if item else str(k.item_id)] = k.quantity
        
        return summary
    
    def reconcile_branch_inventory(self, branch_id: int, item_id: int, 
                                   expected_quantity: float, actual_quantity: float) -> InventoryMovement:
        """Reconcile expected vs actual inventory at branch level"""
        variance = expected_quantity - actual_quantity
        
        movement = InventoryMovement(
            item_id=item_id,
            branch_id=branch_id,
            from_location_type=LocationType.BRANCH_STORE,
            to_location_type=LocationType.BRANCH_STORE,
            quantity=abs(variance),
            movement_type=MovementType.WASTE if variance > 0 else MovementType.RETURN_TO_ANNEX,
            cost_per_unit=0.0,
            total_cost=0.0,
            timestamp=datetime.utcnow(),
            uploaded_by="System",
            approval_status="FLAGGED",
            notes=f"Reconciliation variance: Expected {expected_quantity}, Actual {actual_quantity}",
            expected_quantity=expected_quantity,
            actual_quantity=actual_quantity,
            variance=variance
        )
        self.db.add(movement)
        self.db.commit()
        
        return movement