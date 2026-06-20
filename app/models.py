from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from app.database import Base
import datetime
import enum

# ============ ENUM DEFINITIONS ============

class MovementType(enum.Enum):
    CENTRAL_TO_ANNEX = "CENTRAL_TO_ANNEX"
    ANNEX_TO_BRANCH_STORE = "ANNEX_TO_BRANCH_STORE"
    ANNEX_TO_KITCHEN = "ANNEX_TO_KITCHEN"
    BRANCH_STORE_TO_KITCHEN = "BRANCH_STORE_TO_KITCHEN"
    KITCHEN_TO_SALES = "KITCHEN_TO_SALES"
    WASTE = "WASTE"
    RETURN_TO_ANNEX = "RETURN_TO_ANNEX"
    TRANSFER_IN = "TRANSFER_IN"
    SALE = "SALE"

class LocationType(enum.Enum):
    WAREHOUSE_CENTRAL = "WAREHOUSE_CENTRAL"
    WAREHOUSE_ANNEX = "WAREHOUSE_ANNEX"
    BRANCH_STORE = "BRANCH_STORE"
    BRANCH_KITCHEN = "BRANCH_KITCHEN"
    PRODUCTION = "PRODUCTION"

# ============ INVENTORY MODELS ============

class InventoryItem(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, index=True)
    name = Column(String)
    unit = Column(String)
    reorder_threshold = Column(Float, default=10)
    cost_per_unit = Column(Float, default=0.0)

class WarehouseCentralStock(Base):
    __tablename__ = "warehouse_central_stock"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class WarehouseAnnexStock(Base):
    __tablename__ = "warehouse_annex_stock"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class BranchStoreStock(Base):
    __tablename__ = "branch_store_stock"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class BranchKitchenStock(Base):
    __tablename__ = "branch_kitchen_stock"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    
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
    
    expected_quantity = Column(Float, nullable=True)
    actual_quantity = Column(Float, nullable=True)
    variance = Column(Float, nullable=True)

# ============ FINANCIAL MODELS ============

class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"))
    transaction_date = Column(DateTime, default=datetime.datetime.utcnow)
    category = Column(String)
    sub_category = Column(String)
    amount = Column(Float)
    description = Column(String, nullable=True)
    entered_by = Column(String, default="User")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    statement_type = Column(String)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    data = Column(Text)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)

class ManagementKPI(Base):
    __tablename__ = "management_kpis"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    kpi_name = Column(String)
    kpi_value = Column(Float)
    period = Column(String)
    target = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

class FinancialProjection(Base):
    __tablename__ = "financial_projections"
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    projection_type = Column(String)
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    projected_values = Column(Text)
    actual_values = Column(Text, nullable=True)
    confidence_score = Column(Float, default=0.8)
    model_used = Column(String, default="Moving Average")
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)

# ============ AUTHENTICATION & AUTHORIZATION MODELS ============

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    full_name = Column(String)
    phone = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    role_id = Column(Integer, ForeignKey("roles.id"))
    
    role = relationship("Role", back_populates="users")
    activities = relationship("UserActivity", back_populates="user")

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String, nullable=True)
    permissions = Column(Text)
    
    users = relationship("User", back_populates="role")

class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    resource = Column(String)
    action = Column(String)
    description = Column(String, nullable=True)

class UserActivity(Base):
    __tablename__ = "user_activities"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String)
    resource_type = Column(String)
    resource_id = Column(Integer, nullable=True)
    details = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    
    user = relationship("User", back_populates="activities")

# ============ BRANCH MODEL ============

class Branch(Base):
    __tablename__ = "branches"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    location = Column(String)
    branch_type = Column(String, default="retail")
    has_store = Column(Boolean, default=True)
    has_kitchen = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

# ============ WAREHOUSE MANAGEMENT MODELS ============

class Warehouse(Base):
    __tablename__ = "warehouses"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    code = Column(String, unique=True)
    location = Column(String)
    warehouse_type = Column(String)
    is_active = Column(Boolean, default=True)
    capacity = Column(Float, nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class WarehouseStock(Base):
    __tablename__ = "warehouse_stock"
    id = Column(Integer, primary_key=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float, default=0)
    min_threshold = Column(Float, default=0)
    max_threshold = Column(Float, default=0)
    avg_cost_per_unit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class WarehouseTransfer(Base):
    __tablename__ = "warehouse_transfers"
    id = Column(Integer, primary_key=True)
    from_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    to_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    to_branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    item_id = Column(Integer, ForeignKey("items.id"))
    quantity = Column(Float)
    transfer_date = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default="PENDING")
    created_by = Column(Integer, ForeignKey("users.id"))
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(String, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    created_user = relationship("User", foreign_keys=[created_by])
    approved_user = relationship("User", foreign_keys=[approved_by])

# ============ ALIASES FOR BACKWARD COMPATIBILITY ============
WarehouseStock = WarehouseCentralStock
BranchStock = BranchStoreStock