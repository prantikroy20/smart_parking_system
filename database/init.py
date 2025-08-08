import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection

def initialize_database():
    """
    Initialize the database by creating necessary tables if they don't exist.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Create vehicle_parking_log table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vehicle_parking_log (
                id INT AUTO_INCREMENT PRIMARY KEY,
                plate_number VARCHAR(50) NOT NULL,
                slot_number VARCHAR(20),
                entry_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                exit_time DATETIME NULL,
                parking_fee DECIMAL(10,2) DEFAULT 0.00
            )
        """)
        
        conn.commit()
        cursor.close()
        conn.close()
        print("[DEBUG][init.py] ✅ Database tables initialized successfully")
        return True
    except Exception as e:
        print(f"[ERROR][init.py] ❌ Database initialization failed: {e}")
        return False

if __name__ == "__main__":
    initialize_database()