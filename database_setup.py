# database_setup.py
import sqlite3
import numpy as np
from datetime import datetime, timedelta

def create_mock_database():
    conn = sqlite3.connect('store_data.db')
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            sku TEXT PRIMARY KEY,
            item_name TEXT,
            current_stock INTEGER,
            supplier_name TEXT,
            supplier_email TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales_history (
            date TEXT,
            sku TEXT,
            units_sold INTEGER,
            PRIMARY KEY (date, sku)
        )
    ''')
    
    # Insert sample tracking item
    cursor.execute('''
        INSERT OR REPLACE INTO inventory VALUES 
        ('SKU-9082', 'Premium Coffee Beans 1kg', 45, 'Global Beans Corp', 'orders@globalbeans.com')
    ''')
    
    # Generate 850 days of synthetic daily sales data
    print("Generating historic sales data trends...")
    start_date = datetime(2024, 1, 1)
    dates = [start_date + timedelta(days=x) for x in range(850)]
    
    sales_data = []
    base_sales = 20 
    
    for d in dates:
        weekend_boost = 12 if d.weekday() in [5, 6] else 0
        random_noise = np.random.randint(-5, 6)
        units_sold = max(2, base_sales + weekend_boost + random_noise)
        sales_data.append((d.strftime('%Y-%m-%d'), 'SKU-9082', int(units_sold)))
        
    cursor.executemany('INSERT OR REPLACE INTO sales_history VALUES (?, ?, ?)', sales_data)
    
    conn.commit()
    conn.close()
    print("✅ Phase 1 Complete: Local database 'store_data.db' generated successfully.")

if __name__ == '__main__':
    create_mock_database()