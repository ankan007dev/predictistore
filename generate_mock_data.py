import csv
from datetime import datetime, timedelta
import random

products = [
    {"sku": "SKU-TECH-101", "name": "Quantum Processor", "stock": 450, "supplier": "TechGiant Inc.", "email": "orders@techgiant.com", "base_sales": 20},
    {"sku": "SKU-HOME-405", "name": "Smart LED Bulb", "stock": 1200, "supplier": "Lumina Corp.", "email": "supply@luminacorp.com", "base_sales": 60},
    {"sku": "SKU-OFFC-222", "name": "Ergo Mesh Chair", "stock": 85, "supplier": "FurniMakers LLC", "email": "b2b@furnimakers.com", "base_sales": 5},
    {"sku": "SKU-TECH-205", "name": "Mechanical Keyboard", "stock": 310, "supplier": "TechGiant Inc.", "email": "orders@techgiant.com", "base_sales": 35},
    {"sku": "SKU-HOME-808", "name": "Robot Vacuum V2", "stock": 40, "supplier": "Lumina Corp.", "email": "supply@luminacorp.com", "base_sales": 8},
]

start_date = datetime(2026, 4, 1) # 60+ days ago
num_days = 80

with open('sample_dataset.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(["date", "sku", "item_name", "units_sold", "current_stock", "supplier_name", "supplier_email"])
    
    for day in range(num_days):
        current_date = start_date + timedelta(days=day)
        is_weekend = current_date.weekday() >= 5
        date_str = current_date.strftime("%Y-%m-%d")
        
        for p in products:
            # Sales logic
            sales = p["base_sales"] + random.randint(-int(p["base_sales"]*0.2), int(p["base_sales"]*0.5))
            if is_weekend:
                sales = int(sales * 1.5) # weekend boost
                
            writer.writerow([
                date_str, p["sku"], p["name"], sales, p["stock"], p["supplier"], p["email"]
            ])

print("Successfully generated sample_dataset.csv with multiple products and suppliers.")
