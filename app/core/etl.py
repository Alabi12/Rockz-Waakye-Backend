import pandas as pd
try:
    import pytesseract
except Exception:
    class _MissingTesseract:
        def image_to_string(self, *args, **kwargs):
            raise RuntimeError(
                "pytesseract is not installed or could not be imported. "
                "Install pytesseract and ensure Tesseract OCR is available on PATH."
            )
    pytesseract = _MissingTesseract()

try:
    import pdfplumber
except Exception:
    class _MissingPdfPlumber:
        def open(self, *args, **kwargs):
            raise RuntimeError(
                "pdfplumber is not installed or could not be imported. "
                "Install pdfplumber to parse PDF files."
            )
    pdfplumber = _MissingPdfPlumber()

from PIL import Image
import io
import re
from app.models import InventoryItem, Branch, InventoryMovement, MovementType
from app.database import SessionLocal

def map_item_name_to_sku(name):
    """Maps messy user inputs to standardized SKU"""
    mapping = {
        'rice': 'RICE-50KG',
        'beans': 'BEANS-25KG', 
        'oil': 'OIL-5L',
        'spaghetti': 'PASTA-500G',
        'tomato': 'TOMATO-200G',
        'onion': 'ONION-1KG',
        'salt': 'SALT-500G',
        'maggi': 'MAGGI-10PCS',
        'ginger': 'GINGER-1KG',
        'garlic': 'GARLIC-1KG',
    }
    for key, sku in mapping.items():
        if key in name.lower():
            return sku
    return 'UNKNOWN'

def process_uploaded_file(file_path: str, branch_id: int, db):
    """
    Reads CSV, Excel, or OCRs images/PDFs to standardize inventory movements.
    """
    raw_data = None
    file_ext = file_path.split('.')[-1].lower()
    
    # --- 1. Parse structured files (CSV/Excel) ---
    if file_ext in ['csv', 'xlsx', 'xls']:
        if file_ext == 'csv':
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path, engine='openpyxl')
        raw_data = df.to_dict('records')
    
    # --- 2. Parse PDFs from Offline QBO or scanned delivery notes ---
    elif file_ext == 'pdf':
        try:
            with pdfplumber.open(file_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text()
                matches = re.findall(r'(\w+)\s+(\d+\.?\d*)', text)
                raw_data = [{'item': m[0], 'qty': float(m[1])} for m in matches]
        except Exception as e:
            print(f"PDF parsing error: {e}")
            return 0
    
    # --- 3. Parse Image (Photos of manual logs) ---
    elif file_ext in ['jpg', 'jpeg', 'png']:
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            lines = text.split('\n')
            raw_data = []
            for line in lines:
                parts = line.split()
                if len(parts) >= 2 and parts[-1].replace('.', '').isdigit():
                    raw_data.append({'item': ' '.join(parts[:-1]), 'qty': float(parts[-1])})
        except Exception as e:
            print(f"Image parsing error: {e}")
            return 0

    if not raw_data:
        return 0
    
    # --- 4. Standardize and Insert into Database ---
    processed_count = 0
    for entry in raw_data:
        item_name = entry.get('item') or entry.get('Item') or entry.get('Product')
        qty = entry.get('qty') or entry.get('Quantity') or entry.get('Qty')
        
        if not item_name or not qty:
            continue
            
        sku = map_item_name_to_sku(str(item_name))
        item = db.query(InventoryItem).filter(InventoryItem.sku == sku).first()
        if not item:
            continue
        
        movement = InventoryMovement(
            item_id=item.id,
            branch_id=branch_id,
            from_location='UPLOAD',
            to_location='BRANCH' if branch_id else 'WAREHOUSE',
            quantity=float(qty),
            movement_type='TRANSFER_IN',
            cost_per_unit=0.0,
            uploaded_by='Manager',
            approval_status='PENDING'
        )
        db.add(movement)
        processed_count += 1
    
    db.commit()
    return processed_count