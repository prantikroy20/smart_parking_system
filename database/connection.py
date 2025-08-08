import os
import sys
import mysql.connector

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import database configuration
from config.settings import DATABASE_CONFIG

def get_connection():
    try:
        conn = mysql.connector.connect(
            host=DATABASE_CONFIG['host'],
            user=DATABASE_CONFIG['user'],
            password=DATABASE_CONFIG['password'],
            database=DATABASE_CONFIG['database'],
            port=DATABASE_CONFIG['port']
        )
        print(f"[DEBUG][connection.py] ✅ Database connected successfully to {DATABASE_CONFIG['database']}")
        return conn
    except Exception as e:
        print(f"[ERROR][connection.py] ❌ Database connection failed: {e}")
        raise
