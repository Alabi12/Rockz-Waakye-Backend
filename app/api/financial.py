from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import pandas as pd
import numpy as np
from app.database import get_db
from app.models import (
    Branch, InventoryItem, InventoryMovement,
    BranchStoreStock, BranchKitchenStock,
    FinancialTransaction, FinancialStatement, 
    ManagementKPI, FinancialProjection
)
from app.dependencies import get_current_user

router = APIRouter(prefix="/financial", tags=["Financial"])

# ============ TRANSACTIONS ============

@router.post("/transactions")
def create_transaction(
    branch_id: int,
    category: str,
    sub_category: str,
    amount: float,
    description: str = "",
    db: Session = Depends(get_db)
):
    """Manually enter a financial transaction"""
    try:
        transaction = FinancialTransaction(
            branch_id=branch_id,
            transaction_date=datetime.utcnow(),
            category=category,
            sub_category=sub_category,
            amount=amount,
            description=description,
            entered_by="User"
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return {"message": "Transaction recorded", "id": transaction.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/transactions/{branch_id}")
def get_transactions(branch_id: int, db: Session = Depends(get_db)):
    try:
        transactions = db.query(FinancialTransaction).filter(
            FinancialTransaction.branch_id == branch_id
        ).order_by(FinancialTransaction.transaction_date.desc()).all()
        return [{
            "id": t.id,
            "date": t.transaction_date,
            "category": t.category,
            "sub_category": t.sub_category,
            "amount": t.amount,
            "description": t.description
        } for t in transactions]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============ PROFIT & LOSS ============

@router.get("/profit-loss/{branch_id}")
def get_profit_loss(branch_id: int, period: str = "monthly", db: Session = Depends(get_db)):
    """Generate P&L statement"""
    try:
        # Calculate from inventory movements
        sales = db.query(InventoryMovement).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES'
        ).all()
        
        total_revenue = sum([(s.quantity * s.cost_per_unit) for s in sales]) if sales else 0
        
        # Calculate COGS
        cogs = db.query(InventoryMovement).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'BRANCH_STORE_TO_KITCHEN'
        ).all()
        total_cogs = sum([(c.quantity * c.cost_per_unit) for c in cogs]) if cogs else 0
        
        # Get expenses from financial transactions
        expenses = db.query(FinancialTransaction).filter(
            FinancialTransaction.branch_id == branch_id,
            FinancialTransaction.category == 'Expense'
        ).all()
        total_expenses = sum([e.amount for e in expenses]) if expenses else 0
        
        gross_profit = total_revenue - total_cogs
        net_profit = gross_profit - total_expenses
        
        return {
            "period": period,
            "total_revenue": float(total_revenue),
            "total_cogs": float(total_cogs),
            "gross_profit": float(gross_profit),
            "gross_margin": float((gross_profit / total_revenue * 100) if total_revenue > 0 else 0),
            "total_expenses": float(total_expenses),
            "net_profit": float(net_profit),
            "net_margin": float((net_profit / total_revenue * 100) if total_revenue > 0 else 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============ BALANCE SHEET ============

@router.get("/balance-sheet/{branch_id}")
def get_balance_sheet(branch_id: int, db: Session = Depends(get_db)):
    """Generate balance sheet"""
    try:
        # Assets - Inventory value
        store_stock = db.query(BranchStoreStock).filter(
            BranchStoreStock.branch_id == branch_id
        ).all()
        kitchen_stock = db.query(BranchKitchenStock).filter(
            BranchKitchenStock.branch_id == branch_id
        ).all()
        
        total_inventory = sum([s.quantity * 100 for s in store_stock]) if store_stock else 0
        total_kitchen = sum([k.quantity * 100 for k in kitchen_stock]) if kitchen_stock else 0
        
        # Get cash from financial transactions
        cash = db.query(FinancialTransaction).filter(
            FinancialTransaction.branch_id == branch_id,
            FinancialTransaction.category == 'Cash'
        ).all()
        total_cash = sum([c.amount for c in cash]) if cash else 0
        
        assets = {
            "cash": float(total_cash),
            "inventory": float(total_inventory),
            "kitchen_stock": float(total_kitchen),
            "total_assets": float(total_cash + total_inventory + total_kitchen)
        }
        
        # Liabilities & Equity
        liabilities = db.query(FinancialTransaction).filter(
            FinancialTransaction.branch_id == branch_id,
            FinancialTransaction.category == 'Liability'
        ).all()
        total_liabilities = sum([l.amount for l in liabilities]) if liabilities else 0
        
        equity = db.query(FinancialTransaction).filter(
            FinancialTransaction.branch_id == branch_id,
            FinancialTransaction.category == 'Equity'
        ).all()
        total_equity = sum([e.amount for e in equity]) if equity else 0
        
        return {
            "assets": assets,
            "liabilities": float(total_liabilities),
            "equity": float(total_equity),
            "total_liabilities_equity": float(total_liabilities + total_equity)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============ KPIs ============
@router.get("/kpis/{branch_id}")
def get_kpis(branch_id: int, db: Session = Depends(get_db)):
    """Get management KPIs for a specific branch or all branches"""
    try:
        # If branch_id is 4, get ALL branches (consolidated)
        if branch_id == 4:
            branches = db.query(Branch).all()
            total_sales = 0
            total_orders = 0
            total_inventory = 0
            
            # Calculate totals across all branches
            for branch in branches:
                sales = db.query(InventoryMovement).filter(
                    InventoryMovement.branch_id == branch.id,
                    InventoryMovement.movement_type == 'KITCHEN_TO_SALES'
                ).all()
                branch_sales = sum([s.quantity * s.cost_per_unit for s in sales]) if sales else 0
                total_sales += branch_sales
                total_orders += len(sales)
                
                # Inventory
                store_stock = db.query(BranchStoreStock).filter(
                    BranchStoreStock.branch_id == branch.id
                ).all()
                total_inventory += sum([s.quantity for s in store_stock]) if store_stock else 0
            
            avg_transaction = total_sales / total_orders if total_orders > 0 else 0
            
            # Calculate sales growth (compare last 7 days vs previous 7 days)
            today = datetime.utcnow().date()
            last_week_start = today - timedelta(days=7)
            last_week_end = today
            prev_week_start = today - timedelta(days=14)
            prev_week_end = today - timedelta(days=7)
            
            # Get sales for all branches in the last 7 days
            last_week_sales = db.query(func.sum(InventoryMovement.total_cost)).filter(
                InventoryMovement.movement_type == 'KITCHEN_TO_SALES',
                func.date(InventoryMovement.timestamp) >= last_week_start,
                func.date(InventoryMovement.timestamp) < last_week_end
            ).scalar() or 0
            
            # Get sales for all branches in the previous 7 days
            prev_week_sales = db.query(func.sum(InventoryMovement.total_cost)).filter(
                InventoryMovement.movement_type == 'KITCHEN_TO_SALES',
                func.date(InventoryMovement.timestamp) >= prev_week_start,
                func.date(InventoryMovement.timestamp) < prev_week_end
            ).scalar() or 0
            
            sales_growth = ((last_week_sales - prev_week_sales) / prev_week_sales * 100) if prev_week_sales > 0 else 0
            
            # Calculate inventory turnover (annualized)
            avg_inventory = total_inventory / len(branches) if branches else 1
            inventory_turnover = (total_sales * 12) / avg_inventory if avg_inventory > 0 else 0  # Annualized
            
            return {
                "total_sales": float(total_sales),
                "total_orders": total_orders,
                "average_transaction": float(avg_transaction),
                "inventory_turnover": float(inventory_turnover),
                "sales_growth": float(sales_growth),
                "customer_satisfaction": 4.2  # Placeholder - would need survey data
            }
        
        # Single branch logic (existing code)
        sales = db.query(InventoryMovement).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES'
        ).all()
        
        total_sales = sum([s.quantity * s.cost_per_unit for s in sales]) if sales else 0
        total_orders = len(sales)
        
        # Average transaction value
        avg_transaction = total_sales / total_orders if total_orders > 0 else 0
        
        # Inventory turnover
        store_stock = db.query(BranchStoreStock).filter(
            BranchStoreStock.branch_id == branch_id
        ).all()
        avg_inventory = sum([s.quantity for s in store_stock]) / len(store_stock) if store_stock and len(store_stock) > 0 else 1
        inventory_turnover = (total_sales * 12) / avg_inventory if avg_inventory > 0 else 0  # Annualized
        
        # Calculate sales growth (compare last 7 days vs previous 7 days)
        today = datetime.utcnow().date()
        last_week_start = today - timedelta(days=7)
        last_week_end = today
        prev_week_start = today - timedelta(days=14)
        prev_week_end = today - timedelta(days=7)
        
        last_week_sales = db.query(func.sum(InventoryMovement.total_cost)).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES',
            func.date(InventoryMovement.timestamp) >= last_week_start,
            func.date(InventoryMovement.timestamp) < last_week_end
        ).scalar() or 0
        
        prev_week_sales = db.query(func.sum(InventoryMovement.total_cost)).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES',
            func.date(InventoryMovement.timestamp) >= prev_week_start,
            func.date(InventoryMovement.timestamp) < prev_week_end
        ).scalar() or 0
        
        sales_growth = ((last_week_sales - prev_week_sales) / prev_week_sales * 100) if prev_week_sales > 0 else 0
        
        return {
            "total_sales": float(total_sales),
            "total_orders": total_orders,
            "average_transaction": float(avg_transaction),
            "inventory_turnover": float(inventory_turnover),
            "sales_growth": float(sales_growth),
            "customer_satisfaction": 4.2  # Placeholder - would need survey data
        }
    except Exception as e:
        print(f"Error in KPIs: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
     
# ============ PROJECTIONS ============

@router.get("/projections/{branch_id}")
def get_projections(branch_id: int, days: int = 30, db: Session = Depends(get_db)):
    """AI-powered financial projections"""
    try:
        # Get historical sales data
        sales_data = db.query(InventoryMovement).filter(
            InventoryMovement.branch_id == branch_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES'
        ).order_by(InventoryMovement.timestamp).all()
        
        if len(sales_data) < 7:
            return {"error": "Insufficient data for projections. Need at least 7 days of data."}
        
        # Convert to pandas for analysis
        df = pd.DataFrame([{
            'date': s.timestamp,
            'sales': s.quantity * s.cost_per_unit if s.cost_per_unit else s.quantity * 100
        } for s in sales_data])
        
        df['date'] = pd.to_datetime(df['date'])
        df = df.groupby(pd.Grouper(key='date', freq='D')).sum().reset_index()
        
        # Simple moving average forecast
        window = min(7, len(df))
        df['sma'] = df['sales'].rolling(window=window).mean()
        
        last_avg = df['sma'].iloc[-1] if not df['sma'].isna().all() else df['sales'].mean()
        
        # Project future
        future_dates = pd.date_range(start=df['date'].max() + timedelta(days=1), periods=days)
        projections = [{
            'date': d.strftime('%Y-%m-%d'),
            'projected_sales': float(last_avg * (1 + 0.01 * i))  # 1% growth assumption
        } for i, d in enumerate(future_dates)]
        
        # Historical data for chart
        historical = [{
            'date': d['date'].strftime('%Y-%m-%d'),
            'sales': float(d['sales'])
        } for d in df.to_dict('records') if d['sales'] > 0]
        
        return {
            "historical": historical,
            "projections": projections,
            "confidence_score": 0.75,
            "model_used": "Moving Average with Growth Factor"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============ GROWTH METRICS ============
@router.get("/growth-metrics")
def get_growth_metrics(db: Session = Depends(get_db)):
    """Get business-wide growth metrics for ALL branches"""
    try:
        # Get ALL branches (not just active ones)
        branches = db.query(Branch).all()
        
        if not branches:
            return []
        
        metrics = []
        for branch in branches:
            # Get sales data
            sales = db.query(InventoryMovement).filter(
                InventoryMovement.branch_id == branch.id,
                InventoryMovement.movement_type == 'KITCHEN_TO_SALES'
            ).all()
            
            total_revenue = sum([(s.quantity * s.cost_per_unit) for s in sales]) if sales else 0
            total_sales_units = sum([s.quantity for s in sales]) if sales else 0
            
            # Get store stock
            store_stock = db.query(BranchStoreStock).filter(
                BranchStoreStock.branch_id == branch.id
            ).all()
            total_inventory = sum([s.quantity for s in store_stock]) if store_stock else 0
            
            # Get kitchen stock
            kitchen_stock = db.query(BranchKitchenStock).filter(
                BranchKitchenStock.branch_id == branch.id
            ).all()
            total_kitchen = sum([k.quantity for k in kitchen_stock]) if kitchen_stock else 0
            
            metrics.append({
                "branch": branch.name,
                "branch_id": branch.id,
                "revenue": float(total_revenue),
                "sales_units": float(total_sales_units),
                "inventory_units": float(total_inventory),
                "kitchen_units": float(total_kitchen),
                "revenue_per_unit": float(total_revenue / total_sales_units) if total_sales_units > 0 else 0,
                "inventory_health": float(total_inventory / len(store_stock)) if store_stock and len(store_stock) > 0 else 0,
                "has_store": branch.has_store,
                "has_kitchen": branch.has_kitchen,
                "is_active": branch.is_active
            })
        
        return metrics
    except Exception as e:
        print(f"Error in growth metrics: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))