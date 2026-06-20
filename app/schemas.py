from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class FileUploadResponse(BaseModel):
    filename: str
    branch_id: int
    status: str
    records_processed: int

class InventoryStatusResponse(BaseModel):
    item_name: str
    sku: str
    warehouse_qty: float
    total_branch_qty: float
    forecast_demand_7d: float

class AnomalyAlert(BaseModel):
    branch_name: str
    item_name: str
    shrinkage_percentage: float
    severity: str
    recommendation: str

class ReconciliationFlag(BaseModel):
    branch: str
    item: str
    variance: float
    message: str