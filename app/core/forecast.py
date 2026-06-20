import pandas as pd
from app.database import SessionLocal
from app.models import InventoryMovement, InventoryItem
from datetime import datetime, timedelta
import logging

logging.getLogger('prophet').setLevel(logging.WARNING)

def forecast_warehouse_demand(item_id: int, days_to_forecast=7):
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=90)
        
        # Get sales from kitchen to production - use string value
        sales_data = db.query(
            InventoryMovement.timestamp,
            InventoryMovement.quantity
        ).filter(
            InventoryMovement.item_id == item_id,
            InventoryMovement.movement_type == 'KITCHEN_TO_SALES',  # String, not enum
            InventoryMovement.timestamp >= cutoff
        ).all()
        
        if len(sales_data) < 10:
            return 0.0
        
        df = pd.DataFrame([{
            'ds': d.timestamp.date(),
            'y': float(d.quantity)
        } for d in sales_data])
        
        df = df.groupby('ds').sum().reset_index()
        
        try:
            # Try to use prophet if available
            from prophet import Prophet
            model = Prophet()
            model.fit(df)
            future = model.make_future_dataframe(periods=days_to_forecast)
            forecast = model.predict(future)
            predicted_demand = forecast.tail(days_to_forecast)['yhat'].sum()
        except (ImportError, Exception):
            # Fallback to simple moving average
            predicted_demand = df['y'].mean() * days_to_forecast
        
        return max(0, float(predicted_demand))
    except Exception as e:
        print(f"Error in forecast: {e}")
        return 0.0
    finally:
        db.close()