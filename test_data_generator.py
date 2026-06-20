#!/usr/bin/env python
"""
Complete Test Data Generator for Waakye Supply Chain
Generates 45 days of historical data for accurate AI projections
"""

import os
import sys
import random
import sqlite3
import pandas as pd
from datetime import datetime, timedelta

DB_PATH = "waakye.db"

def create_database():
    """Create all tables with full supply chain"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Drop existing tables to ensure clean schema
    cursor.executescript("""
        DROP TABLE IF EXISTS inventory_movements;
        DROP TABLE IF EXISTS branch_kitchen_stock;
        DROP TABLE IF EXISTS branch_store_stock;
        DROP TABLE IF EXISTS warehouse_annex_stock;
        DROP TABLE IF EXISTS warehouse_central_stock;
        DROP TABLE IF EXISTS financial_transactions;
        DROP TABLE IF EXISTS financial_statements;
        DROP TABLE IF EXISTS management_kpis;
        DROP TABLE IF EXISTS financial_projections;
        DROP TABLE IF EXISTS warehouse_stock;
        DROP TABLE IF EXISTS warehouse_transfers;
        DROP TABLE IF EXISTS warehouses;
        DROP TABLE IF EXISTS user_activities;
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS roles;
        DROP TABLE IF EXISTS permissions;
        DROP TABLE IF EXISTS items;
        DROP TABLE IF EXISTS branches;
    """)
    
    cursor.executescript("""
        -- Branches (UPDATED with new columns)
        CREATE TABLE branches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            location TEXT,
            branch_type TEXT DEFAULT 'retail',
            has_store BOOLEAN DEFAULT 1,
            has_kitchen BOOLEAN DEFAULT 1,
            is_active BOOLEAN DEFAULT 1,
            manager_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Users (for authentication)
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT UNIQUE,
            hashed_password TEXT,
            full_name TEXT,
            phone TEXT,
            is_active BOOLEAN DEFAULT 1,
            is_superuser BOOLEAN DEFAULT 0,
            branch_id INTEGER,
            role_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id),
            FOREIGN KEY (role_id) REFERENCES roles(id)
        );
        
        -- Roles
        CREATE TABLE roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            description TEXT,
            permissions TEXT
        );
        
        -- Permissions
        CREATE TABLE permissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            resource TEXT,
            action TEXT,
            description TEXT
        );
        
        -- User Activities
        CREATE TABLE user_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT,
            resource_type TEXT,
            resource_id INTEGER,
            details TEXT,
            ip_address TEXT,
            user_agent TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        
        -- Inventory Items
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE,
            name TEXT,
            unit TEXT,
            reorder_threshold REAL DEFAULT 10,
            cost_per_unit REAL DEFAULT 0.0
        );
        
        -- Warehouse Central Stock
        CREATE TABLE warehouse_central_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            quantity REAL DEFAULT 0,
            avg_cost_per_unit REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        
        -- Warehouse Annex Stock
        CREATE TABLE warehouse_annex_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            quantity REAL DEFAULT 0,
            avg_cost_per_unit REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        
        -- Branch Store Stock
        CREATE TABLE branch_store_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            item_id INTEGER,
            quantity REAL DEFAULT 0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id),
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        
        -- Branch Kitchen Stock
        CREATE TABLE branch_kitchen_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            item_id INTEGER,
            quantity REAL DEFAULT 0,
            avg_cost_per_unit REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id),
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        
        -- Inventory Movements
        CREATE TABLE inventory_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            branch_id INTEGER,
            from_location_type TEXT,
            from_location_id INTEGER,
            to_location_type TEXT,
            to_location_id INTEGER,
            quantity REAL,
            movement_type TEXT,
            cost_per_unit REAL DEFAULT 0.0,
            total_cost REAL DEFAULT 0.0,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            uploaded_by TEXT DEFAULT 'System',
            approval_status TEXT DEFAULT 'PENDING',
            notes TEXT,
            expected_quantity REAL,
            actual_quantity REAL,
            variance REAL,
            FOREIGN KEY (item_id) REFERENCES items(id),
            FOREIGN KEY (branch_id) REFERENCES branches(id)
        );
        
        -- Financial Transactions
        CREATE TABLE financial_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            transaction_date TIMESTAMP,
            category TEXT,
            sub_category TEXT,
            amount REAL,
            description TEXT,
            entered_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id)
        );
        
        -- Financial Statements
        CREATE TABLE financial_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            statement_type TEXT,
            period_start TIMESTAMP,
            period_end TIMESTAMP,
            data TEXT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id)
        );
        
        -- Management KPIs
        CREATE TABLE management_kpis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            kpi_name TEXT,
            kpi_value REAL,
            period TEXT,
            target REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id)
        );
        
        -- Financial Projections
        CREATE TABLE financial_projections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            branch_id INTEGER,
            projection_type TEXT,
            period_start TIMESTAMP,
            period_end TIMESTAMP,
            projected_values TEXT,
            actual_values TEXT,
            confidence_score REAL DEFAULT 0.8,
            model_used TEXT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (branch_id) REFERENCES branches(id)
        );
        
        -- Warehouses
        CREATE TABLE warehouses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            code TEXT UNIQUE,
            location TEXT,
            warehouse_type TEXT,
            is_active BOOLEAN DEFAULT 1,
            capacity REAL,
            manager_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (manager_id) REFERENCES users(id)
        );
        
        -- Warehouse Stock
        CREATE TABLE warehouse_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            warehouse_id INTEGER,
            item_id INTEGER,
            quantity REAL DEFAULT 0,
            min_threshold REAL DEFAULT 0,
            max_threshold REAL DEFAULT 0,
            avg_cost_per_unit REAL DEFAULT 0.0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        
        -- Warehouse Transfers
        CREATE TABLE warehouse_transfers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_warehouse_id INTEGER,
            to_warehouse_id INTEGER,
            to_branch_id INTEGER,
            item_id INTEGER,
            quantity REAL,
            transfer_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'PENDING',
            created_by INTEGER,
            approved_by INTEGER,
            notes TEXT,
            completed_at TIMESTAMP,
            FOREIGN KEY (from_warehouse_id) REFERENCES warehouses(id),
            FOREIGN KEY (to_warehouse_id) REFERENCES warehouses(id),
            FOREIGN KEY (to_branch_id) REFERENCES branches(id),
            FOREIGN KEY (item_id) REFERENCES items(id),
            FOREIGN KEY (created_by) REFERENCES users(id),
            FOREIGN KEY (approved_by) REFERENCES users(id)
        );
    """)
    
    conn.commit()
    conn.close()
    print("✅ Database tables created/verified")
    
def insert_test_data():
    """Insert comprehensive test data with 45 days of history"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Create Branches
    branches = [
        (1, "Branch A - Accra Mall", "Accra Mall", "retail"),
        (2, "Branch B - Madina Market", "Madina Market", "retail"),
        (3, "Branch C - Tema Station", "Tema Station", "retail"),
    ]
    cursor.executemany(
        "INSERT INTO branches (id, name, location, branch_type) VALUES (?, ?, ?, ?)",
        branches
    )
    print(f"✅ Created {len(branches)} branches")
    
    # 2. Create Inventory Items
    items = [
        (1, "RICE-50KG", "Rice (50kg)", "Bags", 15, 450),
        (2, "BEANS-25KG", "Beans (25kg)", "Bags", 10, 350),
        (3, "OIL-5L", "Cooking Oil (5L)", "Litres", 8, 120),
        (4, "PASTA-500G", "Spaghetti", "Packs", 20, 85),
        (5, "TOMATO-200G", "Tomato Paste", "Cans", 15, 45),
        (6, "ONION-1KG", "Onions", "Bags", 10, 30),
        (7, "SALT-500G", "Salt", "Packs", 8, 15),
        (8, "MAGGI-10PCS", "Maggi Cubes", "Packs", 10, 25),
    ]
    cursor.executemany(
        "INSERT INTO items (id, sku, name, unit, reorder_threshold, cost_per_unit) VALUES (?, ?, ?, ?, ?, ?)",
        items
    )
    print(f"✅ Created {len(items)} inventory items")
    
    # 3. Warehouse Central (Bulk storage)
    central_data = [
        (1, 500, 450), (2, 300, 350), (3, 200, 120),
        (4, 400, 85), (5, 350, 45), (6, 250, 30),
        (7, 150, 15), (8, 200, 25),
    ]
    cursor.executemany(
        "INSERT INTO warehouse_central_stock (item_id, quantity, avg_cost_per_unit) VALUES (?, ?, ?)",
        central_data
    )
    print(f"✅ Created Warehouse Central stock")
    
    # 4. Warehouse Annex (Distribution Hub)
    annex_data = [
        (1, 200, 450), (2, 120, 350), (3, 80, 120),
        (4, 150, 85), (5, 100, 45), (6, 80, 30),
        (7, 50, 15), (8, 60, 25),
    ]
    cursor.executemany(
        "INSERT INTO warehouse_annex_stock (item_id, quantity, avg_cost_per_unit) VALUES (?, ?, ?)",
        annex_data
    )
    print(f"✅ Created Warehouse Annex stock")
    
    # 5. Branch Store Stock
    branch_stores = []
    store_quantities = {
        1: [40, 25, 18, 35, 25, 18, 12, 15],
        2: [30, 20, 15, 28, 20, 15, 10, 12],
        3: [25, 18, 12, 22, 18, 12, 8, 10],
    }
    for branch_id, qty_list in store_quantities.items():
        for item_id, qty in enumerate(qty_list, start=1):
            branch_stores.append((branch_id, item_id, qty))
    
    cursor.executemany(
        "INSERT INTO branch_store_stock (branch_id, item_id, quantity) VALUES (?, ?, ?)",
        branch_stores
    )
    print(f"✅ Created Branch Store stock")
    
    # 6. Branch Kitchen Stock
    branch_kitchens = []
    kitchen_quantities = {
        1: [10, 8, 5, 12, 8, 6, 4, 5],
        2: [8, 6, 4, 10, 6, 5, 3, 4],
        3: [6, 5, 3, 8, 5, 4, 2, 3],
    }
    for branch_id, qty_list in kitchen_quantities.items():
        for item_id, qty in enumerate(qty_list, start=1):
            branch_kitchens.append((branch_id, item_id, qty, 0.0))
    
    cursor.executemany(
        "INSERT INTO branch_kitchen_stock (branch_id, item_id, quantity, avg_cost_per_unit) VALUES (?, ?, ?, ?)",
        branch_kitchens
    )
    print(f"✅ Created Branch Kitchen stock")
    
    # 7. Generate 45 Days of Inventory Movements with Realistic Patterns
    today = datetime.now().date()
    movements = []
    movement_id = 1
    
    # Item prices for calculating revenue
    item_prices = {
        1: 450, 2: 350, 3: 120, 4: 85,
        5: 45, 6: 30, 7: 15, 8: 25
    }
    
    # Day of week patterns (weekends have higher sales)
    def get_day_factor(date):
        weekday = date.weekday()
        if weekday >= 5:  # Saturday (5) or Sunday (6)
            return random.uniform(1.3, 1.8)  # Higher sales on weekends
        else:
            return random.uniform(0.7, 1.2)  # Normal weekdays
    
    # Generate movements for 45 days
    for day in range(45, -1, -1):
        date = today - timedelta(days=day)
        date_str = date.strftime("%Y-%m-%d %H:%M:%S")
        day_factor = get_day_factor(date)
        
        for branch_id in [1, 2, 3]:
            # Central → Annex (1-2 per day)
            for _ in range(random.randint(1, 2)):
                item_id = random.randint(1, 8)
                qty = random.randint(10, 30)
                cost = item_prices[item_id] * random.uniform(0.9, 1.1)
                movements.append((
                    movement_id, item_id, None,
                    'WAREHOUSE_CENTRAL', None,
                    'WAREHOUSE_ANNEX', None,
                    qty, 'CENTRAL_TO_ANNEX', round(cost, 2), round(qty * cost, 2),
                    date_str, 'System', 'APPROVED', 
                    f'Transfer to Annex - Day {day}', None, None, None
                ))
                movement_id += 1
            
            # Annex → Branch Store (2-3 per day)
            for _ in range(random.randint(2, 3)):
                item_id = random.randint(1, 8)
                qty = random.randint(5, 15)
                cost = item_prices[item_id] * random.uniform(0.95, 1.05)
                movements.append((
                    movement_id, item_id, branch_id,
                    'WAREHOUSE_ANNEX', None,
                    'BRANCH_STORE', branch_id,
                    qty, 'ANNEX_TO_BRANCH_STORE', round(cost, 2), round(qty * cost, 2),
                    date_str, 'System', 'APPROVED',
                    f'Annex to Branch {branch_id} - Day {day}', None, None, None
                ))
                movement_id += 1
            
            # Branch Store → Kitchen (2-4 per day)
            for _ in range(random.randint(2, 4)):
                item_id = random.randint(1, 8)
                qty = random.randint(2, 8)
                movements.append((
                    movement_id, item_id, branch_id,
                    'BRANCH_STORE', branch_id,
                    'BRANCH_KITCHEN', branch_id,
                    qty, 'BRANCH_STORE_TO_KITCHEN', 0, 0,
                    date_str, 'System', 'APPROVED',
                    f'Store to Kitchen - Branch {branch_id}', None, None, None
                ))
                movement_id += 1
            
            # Kitchen → Sales (5-15 per day based on day factor)
            sales_count = int(random.randint(5, 12) * day_factor)
            for _ in range(sales_count):
                item_id = random.randint(1, 8)
                qty = random.randint(1, 5)
                # Use a markup of 100-150% for selling price
                cost = item_prices[item_id] * random.uniform(1.0, 1.5)
                movements.append((
                    movement_id, item_id, branch_id,
                    'BRANCH_KITCHEN', branch_id,
                    'PRODUCTION', None,
                    qty, 'KITCHEN_TO_SALES', round(cost, 2), round(qty * cost, 2),
                    date_str, 'System', 'APPROVED',
                    f'Sales - Branch {branch_id} - Day {day}', None, None, None
                ))
                movement_id += 1
    
    # Insert movements in batches
    batch_size = 1000
    for i in range(0, len(movements), batch_size):
        batch = movements[i:i+batch_size]
        cursor.executemany("""
            INSERT INTO inventory_movements 
            (id, item_id, branch_id, from_location_type, from_location_id,
             to_location_type, to_location_id, quantity, movement_type,
             cost_per_unit, total_cost, timestamp, uploaded_by, approval_status,
             notes, expected_quantity, actual_quantity, variance)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, batch)
    
    print(f"✅ Created {len(movements)} inventory movements over 45 days")
    
    # 8. Add Financial Transactions
    financial_data = []
    categories = ['Revenue', 'Expense', 'Cash']
    expense_types = ['Rent', 'Utilities', 'Salaries', 'Supplies', 'Transport', 'Marketing']
    
    for day in range(30, -1, -1):
        date = today - timedelta(days=day)
        date_str = date.strftime("%Y-%m-%d %H:%M:%S")
        
        for branch_id in [1, 2, 3]:
            # Add monthly expenses
            if day % 30 == 0:
                financial_data.append((
                    branch_id, date_str, 'Expense', 'Rent', 2000.00, 
                    f'Monthly rent - {date.strftime("%B %Y")}', 'System'
                ))
                financial_data.append((
                    branch_id, date_str, 'Expense', 'Salaries', 5000.00,
                    f'Monthly salaries - {date.strftime("%B %Y")}', 'System'
                ))
            
            # Add random expenses
            if random.random() > 0.7:
                expense_type = random.choice(expense_types)
                amount = random.uniform(50, 500)
                financial_data.append((
                    branch_id, date_str, 'Expense', expense_type, round(amount, 2),
                    f'{expense_type} expense', 'System'
                ))
            
            # Add cash transactions
            if random.random() > 0.8:
                amount = random.uniform(100, 2000)
                financial_data.append((
                    branch_id, date_str, 'Cash', 'Cash In', round(amount, 2),
                    'Cash deposit', 'System'
                ))
    
    cursor.executemany("""
        INSERT INTO financial_transactions 
        (branch_id, transaction_date, category, sub_category, amount, description, entered_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, financial_data)
    print(f"✅ Created {len(financial_data)} financial transactions")
    
    conn.commit()
    conn.close()
    print("\n🎉 ALL TEST DATA GENERATED SUCCESSFULLY!")
    print(f"   - {len(movements)} inventory movements")
    print(f"   - {len(financial_data)} financial transactions")
    print(f"   - 45 days of historical data for accurate AI projections")

def generate_inventory_reports():
    """Generate comprehensive inventory reports"""
    conn = sqlite3.connect(DB_PATH)
    
    print("\n📊 DATA SUMMARY")
    print("=" * 60)
    
    # Check data counts
    tables = [
        ('branches', 'Branches'),
        ('items', 'Inventory Items'),
        ('inventory_movements', 'Inventory Movements'),
        ('financial_transactions', 'Financial Transactions'),
    ]
    
    for table, label in tables:
        count = pd.read_sql(f"SELECT COUNT(*) as count FROM {table}", conn)['count'][0]
        print(f"   {label}: {count}")
    
    # Get date range
    date_range = pd.read_sql("""
        SELECT MIN(timestamp) as first, MAX(timestamp) as last 
        FROM inventory_movements
    """, conn)
    print(f"\n   Data Range: {date_range['first'][0]} to {date_range['last'][0]}")
    
    # Get sales summary
    sales_summary = pd.read_sql("""
        SELECT 
            branch_id,
            COUNT(*) as sales_count,
            SUM(quantity) as total_units,
            SUM(total_cost) as total_revenue
        FROM inventory_movements
        WHERE movement_type = 'KITCHEN_TO_SALES'
        GROUP BY branch_id
    """, conn)
    print("\n📈 SALES SUMMARY BY BRANCH:")
    print(sales_summary.to_string(index=False))
    
    conn.close()

def generate_csv_test_files():
    """Generate CSV files for manual upload"""
    print("\n📁 Generating test CSV files...")
    
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Branch transfer file
    branch_data = {
        "Item": ["Rice (50kg)", "Beans (25kg)", "Oil (5L)", "Spaghetti", "Tomato Paste"],
        "Quantity": [15, 10, 8, 12, 10],
        "From": ["Annex Warehouse"] * 5,
        "To": ["Branch A", "Branch B", "Branch C", "Branch A", "Branch B"],
        "Date": [today] * 5
    }
    pd.DataFrame(branch_data).to_csv("test_branch_transfer.csv", index=False)
    print("   ✅ Created test_branch_transfer.csv")
    
    # Sales data file (for revenue testing)
    sales_data = {
        "Item": ["Rice (50kg)", "Beans (25kg)", "Oil (5L)", "Spaghetti", "Tomato Paste"],
        "Quantity Sold": [12, 8, 6, 10, 8],
        "Selling Price": [550, 450, 180, 120, 65],
        "Date": [today] * 5
    }
    pd.DataFrame(sales_data).to_csv("test_sales_data.csv", index=False)
    print("   ✅ Created test_sales_data.csv")

if __name__ == "__main__":
    print("🚀 Generating Waakye Supply Chain Test Data with 45 Days History...\n")
    
    create_database()
    insert_test_data()
    generate_inventory_reports()
    generate_csv_test_files()
    
    print("\n🎯 NEXT STEPS:")
    print("1. Run backend: python -m app.main")
    print("2. Run frontend: npm run dev")
    print("3. Visit the AI Projections page - you should now see forecasts!")
    print("\n📁 Test files created:")
    print("   - test_branch_transfer.csv")
    print("   - test_sales_data.csv")