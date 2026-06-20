from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
import uvicorn

# Import routers directly from their files
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.branches import router as branches_router
from app.api.warehouse import router as warehouse_router
from app.api.upload import router as upload_router
from app.api.analytics import router as analytics_router
from app.api.financial import router as financial_router

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Waakye AI Financial Ops",
    description="Complete Financial & Inventory Management System",
    version="2.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(branches_router)
app.include_router(warehouse_router)
app.include_router(upload_router)
app.include_router(analytics_router)
app.include_router(financial_router)

@app.get("/")
def root():
    return {
        "message": "Waakye AI System v2.0",
        "status": "running",
        "endpoints": {
            "auth": "/auth",
            "users": "/users",
            "branches": "/branches",
            "warehouse": "/warehouse",
            "upload": "/upload",
            "analytics": "/analytics",
            "financial": "/financial"
        }
    }

@app.get("/health")
def health_check():
    return {"status": "running", "version": "2.0"}

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )