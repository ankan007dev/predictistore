from fastapi import FastAPI, HTTPException, Query, UploadFile, File
from typing import Optional
import csv
import io
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sqlite3
import random
from datetime import datetime, timedelta
import os

from backend.forecaster import train_and_forecast

app = FastAPI(title="PredictiStore API")

# Allow CORS for local frontend testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "predictistore.db"

# ----------------- Database Setup ----------------- #

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            sku TEXT PRIMARY KEY,
            item_name TEXT,
            current_stock INTEGER,
            supplier_name TEXT,
            supplier_email TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            sku TEXT,
            units_sold INTEGER,
            FOREIGN KEY(sku) REFERENCES inventory(sku)
        )
    """)
    
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    init_db()

# ----------------- API Models ----------------- #

class StockUpdateRequest(BaseModel):
    sku: str
    new_stock: int

class EmailGenerateRequest(BaseModel):
    sku: str
    current_stock: int
    forecast_demand: int
    deficit: int

class ProductAddRequest(BaseModel):
    sku: str
    item_name: str
    current_stock: int
    supplier_name: str
    supplier_email: str

# ----------------- API Endpoints ----------------- #

@app.get("/api/dashboard")
def get_dashboard(sku: Optional[str] = None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if sku:
        cursor.execute("SELECT sku, item_name, current_stock, supplier_name, supplier_email FROM inventory WHERE sku = ?", (sku,))
    else:
        cursor.execute("SELECT sku, item_name, current_stock, supplier_name, supplier_email FROM inventory LIMIT 1")
    
    product = cursor.fetchone()
    
    if not product:
        conn.close()
        raise HTTPException(status_code=404, detail="No inventory found")
        
    sku, item_name, current_stock, supplier_name, supplier_email = product
    
    # Get last 30 days of sales for charting
    cursor.execute("SELECT date, units_sold FROM sales_history WHERE sku = ? ORDER BY date DESC LIMIT 30", (sku,))
    history = cursor.fetchall()
    conn.close()
    
    # Sort history chronologically
    history.reverse()
    historical_dates = [row[0] for row in history]
    historical_sales = [row[1] for row in history]
    
    # Call Forecaster
    forecast_data = train_and_forecast(sku)
    
    return {
        "sku": sku,
        "item_name": item_name,
        "current_stock": current_stock,
        "supplier_name": supplier_name,
        "supplier_email": supplier_email,
        "historical_dates": historical_dates,
        "historical_sales": historical_sales,
        "forecast_dates": forecast_data["forecast_dates"],
        "forecast_values": forecast_data["forecast_values"],
        "cumulative_14_day_demand": forecast_data["cumulative_14_day_demand"],
        "stockout_risk": "HIGH" if forecast_data["cumulative_14_day_demand"] > current_stock else "LOW",
        "deficit": max(0, forecast_data["cumulative_14_day_demand"] - current_stock)
    }

@app.post("/api/update-stock")
def update_stock(req: StockUpdateRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET current_stock = ? WHERE sku = ?", (req.new_stock, req.sku))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="SKU not found")
    conn.commit()
    conn.close()
    return {"message": "Stock updated successfully", "new_stock": req.new_stock}

@app.post("/api/generate-email")
def generate_email(req: EmailGenerateRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT item_name, supplier_name FROM inventory WHERE sku = ?", (req.sku,))
    product = cursor.fetchone()
    conn.close()
    
    if not product:
        raise HTTPException(status_code=404, detail="SKU not found")
        
    item_name, supplier_name = product
    
    # Recommend ordering slightly more than the deficit for buffer
    recommended_order = req.deficit + 50 
    
    email_draft = f"""Subject: Urgent: Procurement Request for {item_name} (SKU: {req.sku})

Dear {supplier_name} Team,

I hope this email finds you well.

Our automated inventory forecasting system, PredictiStore, has identified a critical stockout risk for the following item over the next 14 days based on recent consumer purchasing momentum.

Product: {item_name}
SKU: {req.sku}
Current Stock: {req.current_stock} units
14-Day Forecasted Demand: {req.forecast_demand} units
Projected Deficit: {req.deficit} units

To ensure seamless operations, we would like to place an immediate order for {recommended_order} units of {req.sku}.

Please confirm receipt of this request and provide an estimated delivery timeline and invoice at your earliest convenience.

Best regards,

Procurement Automation Agent
PredictiStore Operations
"""

    return {"email_draft": email_draft}

@app.get("/api/inventory")
def get_inventory():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT sku, item_name, current_stock, supplier_name, supplier_email FROM inventory")
    items = cursor.fetchall()
    conn.close()
    return [{"sku": row[0], "item_name": row[1], "current_stock": row[2], "supplier_name": row[3], "supplier_email": row[4]} for row in items]

@app.post("/api/inventory")
def add_inventory(req: ProductAddRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO inventory (sku, item_name, current_stock, supplier_name, supplier_email)
            VALUES (?, ?, ?, ?, ?)
        """, (req.sku, req.item_name, req.current_stock, req.supplier_name, req.supplier_email))
        
        # Seed 30 days of historical sales data for the new product so charting doesn't break
        base_date = datetime.now() - timedelta(days=30)
        sales_data = []
        for i in range(30):
            current_date = base_date + timedelta(days=i)
            units_sold = random.randint(5, 15)
            sales_data.append((current_date.strftime("%Y-%m-%d"), req.sku, units_sold))
            
        cursor.executemany("""
            INSERT INTO sales_history (date, sku, units_sold)
            VALUES (?, ?, ?)
        """, sales_data)
        
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="SKU already exists")
    conn.close()
    return {"message": "Product added successfully"}

@app.post("/api/upload-dataset")
async def upload_dataset(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a CSV.")
    
    contents = await file.read()
    try:
        decoded = contents.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Error decoding file. Please ensure it is UTF-8 encoded.")

    reader = csv.DictReader(io.StringIO(decoded))
    
    # Expected columns: date, sku, item_name, units_sold, current_stock, supplier_name, supplier_email
    expected_cols = {"date", "sku", "item_name", "units_sold", "current_stock", "supplier_name", "supplier_email"}
    if not expected_cols.issubset(set(reader.fieldnames or [])):
        raise HTTPException(status_code=400, detail=f"CSV is missing required columns. Expected: {expected_cols}")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    skus_added = set()
    sales_count = 0
    
    for row in reader:
        # UPSERT logic for inventory (using INSERT OR REPLACE, assuming sku is PK)
        cursor.execute("""
            INSERT OR REPLACE INTO inventory (sku, item_name, current_stock, supplier_name, supplier_email)
            VALUES (?, ?, ?, ?, ?)
        """, (row["sku"], row["item_name"], int(row["current_stock"]), row["supplier_name"], row["supplier_email"]))
        
        skus_added.add(row["sku"])
        
        # Insert into sales history
        cursor.execute("""
            INSERT INTO sales_history (date, sku, units_sold)
            VALUES (?, ?, ?)
        """, (row["date"], row["sku"], int(row["units_sold"])))
        sales_count += 1
        
    conn.commit()
    conn.close()
    
    return {"message": f"Successfully processed dataset. Updated {len(skus_added)} SKUs and added {sales_count} sales records."}

# ----------------- Serve Frontend ----------------- #
# Assuming script is run from project root: uvicorn backend.main:app
if os.path.exists("frontend"):
    app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
def serve_frontend():
    if os.path.exists("frontend/index.html"):
        return FileResponse("frontend/index.html")
    return {"error": "Frontend not found."}

@app.get("/dashboard")
def serve_dashboard():
    # Alias for / to support user going to /dashboard
    if os.path.exists("frontend/index.html"):
        return FileResponse("frontend/index.html")
    return {"error": "Frontend not found."}
