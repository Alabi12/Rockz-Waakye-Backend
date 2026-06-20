"""
Initialize database with default roles and admin user
"""

import json
from app.database import SessionLocal, engine, Base
from app.models import Role, User, Permission
from app.core.security import get_password_hash

def init_db():
    db = SessionLocal()
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create default roles
    roles = [
        {
            "name": "admin",
            "description": "Full system access",
            "permissions": ["*"]  # All permissions
        },
        {
            "name": "manager",
            "description": "Branch manager",
            "permissions": [
                "view_inventory", "edit_inventory", "view_reports",
                "manage_stock", "view_users", "view_branches"
            ]
        },
        {
            "name": "cashier",
            "description": "Cashier",
            "permissions": [
                "view_inventory", "record_sales", "view_reports"
            ]
        },
        {
            "name": "warehouse_staff",
            "description": "Warehouse staff",
            "permissions": [
                "view_inventory", "edit_inventory", "manage_warehouse_stock",
                "create_transfers", "view_transfers"
            ]
        }
    ]
    
    for role_data in roles:
        role = db.query(Role).filter(Role.name == role_data["name"]).first()
        if not role:
            role = Role(
                name=role_data["name"],
                description=role_data["description"],
                permissions=json.dumps(role_data["permissions"])
            )
            db.add(role)
    
    db.commit()
    
    # Get admin role
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    
    # Create admin user if not exists
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            email="admin@waakye.com",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            role_id=admin_role.id,
            is_superuser=True,
            is_active=True
        )
        db.add(admin)
        db.commit()
        print("✅ Admin user created: username='admin', password='admin123'")
    
    print("✅ Database initialized successfully")

if __name__ == "__main__":
    init_db()