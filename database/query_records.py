import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection

def query_all_records():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM vehicle_parking_log")
        rows = cursor.fetchall()
        
        print("\n===== Database Records =====")
        print("ID | Plate Number | Slot Number | Entry Time | Exit Time | Parking Fee")
        print("-" * 80)
        
        for row in rows:
            print(f"{row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]}")
        
        cursor.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"[ERROR] Failed to query records: {e}")
        return []

if __name__ == "__main__":
    query_all_records()
    