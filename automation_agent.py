# automation_agent.py
import sqlite3
import requests
from train_model import run_model_forecasting

def check_and_automate_procurement():
    # 1. Fetch future projection values from Phase 3
    projected_demand = run_model_forecasting()
    
    # 2. Extract present inventory records from SQLite
    conn = sqlite3.connect('store_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT sku, item_name, current_stock, supplier_name, supplier_email FROM inventory WHERE sku='SKU-9082'")
    sku, item_name, current_stock, supplier_name, supplier_email = cursor.fetchone()
    conn.close()
    
    print(f"\n📋 Current Status Evaluation for {sku}:")
    print(f"   - Units on Shelf: {current_stock}")
    print(f"   - Expected Sales (Next 14 Days): {projected_demand}")
    
    # 3. Decision Logic: Is a stockout coming?
    net_shortage = projected_demand - current_stock
    
    if net_shortage > 0:
        recommended_order = net_shortage + 40  # Shortage count plus an added safety buffer
        print(f"⚠️ Stockout Alert! Deficit of {net_shortage} units expected. Activating AI Agent...")
        
        # 4. Agentic Prompting Layer
        prompt = f"""
        You are an automated corporate inventory procurement AI assistant.
        Write a concise, professional restock supply request email to:
        Supplier: {supplier_name} ({supplier_email})
        
        Details:
        - Item Name: {item_name} (ID: {sku})
        - Target Order Volume: {recommended_order} units
        
        Include a professional subject line. Keep the email formal and to the point.
        """
        
        # Fallback strategy: Tries local running Ollama instance first. 
        # If offline, generates a structured text fallback automatically.
        try:
            response = requests.post(
                'http://localhost:11434/api/generate',
                json={'model': 'llama3', 'prompt': prompt, 'stream': False},
                timeout=5
            )
            email_output = response.json()['response']
        except Exception:
            email_output = f"""
Subject: URGENT: Supply Replenishment Request for {sku}

Dear {supplier_name} Team,

Based on our automated predictive analytics system, our current inventory levels for {item_name} ({sku}) are projected to run out due to high demand over the next two weeks.

We would like to place an immediate order for {recommended_order} units. Please confirm your current availability and estimated delivery timeline at your earliest convenience.

Best Regards,
PredictiStore Automated Operations
            """
            
        print("\n--- 🤖 AI Generated Supplier Procurement Document ---")
        print(email_output.strip())
        print("-------------------------------------------------------")
        print("✅ Execution Complete: Supply email drafted successfully.")
    else:
        print("✅ Stock level secure. Current inventory satisfies 14-day projection metrics.")

if __name__ == '__main__':
    check_and_automate_procurement()