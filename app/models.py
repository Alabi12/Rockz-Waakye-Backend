from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.database import Base
import datetime
import enum

class MovementType(enum.Enum):
    # Warehouse movements
    CENTRAL_TO_ANNEX = "CENTRAL_TO_ANNEX"
    ANNEX_TO_BRANCH_STORE = "ANNEX_TO_BRANCH_STORE"
    ANNEX_TO_KITCHEN = "ANNEX_TO_KITCHEN"
    
    # Branch movements
    BRANCH_STORE_TO_KITCHEN = "BRANCH_STORE_TO_KITCHEN"
    KITCHEN_TO_SALES = "KITCHEN_TO_SALES"
    
    # Waste/Returns
    WASTE = "WASTE"
    RETURN_TO_ANNEX = "RETURN_TO_ANNEX"
    TRANSFER_IN = "TRANSFER_IN"  # For uploaded files
    SALE = "SALE"  # For sales

class LocationType(enum.Enum):
    WAREHOUSE_CENTRAL = "WAREHOUSE_CENTRAL"
    WAREHOUSE_ANNEX = "WAREHOUSE_ANNEX"
    BRANCH_STORE = "BRANCH_STORE"
    BRANCH_KITCHEN = "BRANCH_KITCHEN"
    PRODUCTION = "PRODUCTION"  # Sold to customer

class Branch(Base):
    __tablename__ = "branches"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    location = Column(String)
    branch_type = Column(String, default="retail")  # retail, kitchen

class InventoryItem(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, index=True)
    name = Column(String)
    unit = Column(String)
    reorder_threshold = Column(Float, default=10)
    cost_per_unit = Column(Float, default=0.0)

class WarehouseCentralStock(Base):
    """Bulk storage at HQ"""
    __tablename__ = "warehouse_central_stock"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class WarehouseAnnexStock(Base):
    """Distribution hub stock"""
    __tablename__ = "warehouse_annex_stock"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class BranchStoreStock(Base):
    """Branch store room stock"""
    __tablename__ = "branch_store_stock"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class BranchKitchenStock(Base):
    """Branch kitchen stock (ready for production)"""
    __tablename__ = "branch_kitchen_stock"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class InventoryMovement(Base):
    """Track all inventory movements"""
    __tablename__ = "inventory_movements"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    
    # Source and destination
    from_location_type = Column(String, nullable=True)
    from_location_id = Column(Integer, nullable=True)
    to_location_type = Column(String, nullable=True)
    to_location_id = Column(Integer, nullable=True)
    
    quantity = Column(Float)
    movement_type = Column(String)
    cost_per_unit = Column(Float, default=0.0)
    total_cost = Column(Float, default=0.0)
    
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    uploaded_by = Column(String, default="System")
    approval_status = Column(String, default="PENDING")
    notes = Column(String, nullable=True)
    
    # For reconciliation
    expected_quantity = Column(Float, nullable=True)
    actual_quantity = Column(Float, nullable=True)
    variance = Column(Float, nullable=True)

# For backward compatibility with existing code
WarehouseStock = WarehouseCentralStock  # Alias for existing code

# Add these new classes at the end of your models.py file

class FinancialTransaction(Base):
    """Manual financial data entry"""
    __tablename__ = "financial_transactions"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    transaction_date = Column(DateTime, default=datetime.datetime.utcnow)
    category = Column(String)  # Revenue, COGS, Expenses, etc.
    sub_category = Column(String)  # Rent, Utilities, Salaries, etc.
    amount = Column(Float)
    description = Column(String, nullable=True)
    entered_by = Column(String, default="User")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class FinancialStatement(Base):
    """Generated financial statements"""
    __tablename__ = "financial_statements"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    statement_type = Column(String)  # P&L, Balance Sheet, Cash Flow
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    data = Column(String)  # JSON string of statement data
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)

class ManagementKPI(Base):
    """Management KPIs and metrics"""
    __tablename__ = "management_kpis"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    kpi_name = Column(String)
    kpi_value = Column(Float)
    period = Column(String)  # Daily, Weekly, Monthly
    target = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

class FinancialProjection(Base):
    """AI-generated financial projections"""
    __tablename__ = "financial_projections"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    projection_type = Column(String)  # Revenue, Cash Flow, Profit
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    projected_values = Column(String)  # JSON array
    actual_values = Column(String, nullable=True)  # JSON array
    confidence_score = Column(Float, default=0.8)
    model_used = Column(String, default="Moving Average")
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)