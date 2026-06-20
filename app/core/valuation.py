from app.database import SessionLocal
from app.models import InventoryMovement, InventoryItem
from collections import deque
from sqlalchemy import func

class FIFOValuator:
    """Manages FIFO queues for each SKU."""
    def __init__(self):
        self.queues = {}

    def add_purchase(self, sku, qty, cost_per_unit):
        if sku not in self.queues:
            self.queues[sku] = deque()
        self.queues[sku].append({'qty': qty, 'cost': cost_per_unit})

    def consume(self, sku, qty_to_sell):
        if sku not in self.queues or not self.queues[sku]:
            return 0.0, 0.0
        
        total_cost = 0.0
        remaining_to_sell = qty_to_sell
        
        while remaining_to_sell > 0 and self.queues[sku]:
            batch = self.queues[sku][0]
            if batch['qty'] <= remaining_to_sell:
                total_cost += batch['qty'] * batch['cost']
                remaining_to_sell -= batch['qty']
                self.queues[sku].popleft()
            else:
                total_cost += remaining_to_sell * batch['cost']
                batch['qty'] -= remaining_to_sell
                remaining_to_sell = 0
        
        avg_cost = total_cost / qty_to_sell if qty_to_sell > 0 else 0
        return total_cost, avg_cost

fifo_engine = FIFOValuator()

def update_movement_costs(db):
    """Assigns actual FIFO costs to pending movements."""
    try:
        movements = db.query(InventoryMovement).filter(
            InventoryMovement.cost_per_unit == 0.0,
            InventoryMovement.movement_type.in_(['KITCHEN_TO_SALES', 'SALE'])  # Use strings
        ).all()
        
        for mov in movements:
            item = db.query(InventoryItem).filter(InventoryItem.id == mov.item_id).first()
            if not item:
                continue
            total_cost, avg_cost = fifo_engine.consume(item.sku, mov.quantity)
            mov.cost_per_unit = avg_cost if avg_cost > 0 else 0.0
            mov.total_cost = mov.cost_per_unit * mov.quantity
            db.add(mov)
        db.commit()
    except Exception as e:
        print(f"Error updating movement costs: {e}")
        db.rollback()