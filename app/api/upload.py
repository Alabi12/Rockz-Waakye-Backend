from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.etl import process_uploaded_file
import shutil
import os

router = APIRouter(prefix="/upload", tags=["Data Ingestion"])
UPLOAD_DIR = "uploads/"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def process_in_background(file_path: str, branch_id: int, db: Session):
    try:
        processed = process_uploaded_file(file_path, branch_id, db)
        print(f"Successfully processed {processed} records for Branch {branch_id}")
    except Exception as e:
        print(f"Background processing failed: {str(e)}")

@router.post("/{branch_id}")
async def upload_inventory_file(
    background_tasks: BackgroundTasks,
    branch_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    file_path = os.path.join(UPLOAD_DIR, f"{branch_id}_{file.filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    background_tasks.add_task(process_in_background, file_path, branch_id, db)
    
    return {
        "status": "File received. AI is processing.",
        "branch_id": branch_id,
        "filename": file.filename
    }