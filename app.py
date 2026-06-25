import uvicorn
import os

if __name__ == "__main__":
    print("Starting PredictiStore server on http://localhost:8001")
    # Make sure we run from the project root
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Auto-wipe the old database with the headphone data to force a clean slate
    db_file = "predictistore.db"
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
            print("Successfully deleted old predictistore.db for a clean start!")
        except Exception as e:
            print(f"Error deleting old db (it might be locked): {e}")

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8001, reload=True)
