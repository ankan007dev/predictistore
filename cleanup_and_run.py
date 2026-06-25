import os
import sys

db_file = "predictistore.db"
if os.path.exists(db_file):
    try:
        os.remove(db_file)
        print(f"Successfully deleted {db_file}")
    except Exception as e:
        print(f"Error deleting {db_file}: {e}")

print("Database cleaned up. Now run `python app.py` to start the fresh server.")
