import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("🔍 Starting DB connection test...")

try:
    # ✅ Import the get_connection() method from your database module
    from database.connection import get_connection
    print("📦 Imported connection module.")

    # ✅ Get connection object
    conn = get_connection()
    print("🔌 Connection object received.")

    # ✅ Create cursor and query the database name
    cursor = conn.cursor()
    print("📄 Cursor created.")

    cursor.execute("SELECT DATABASE();")
    db_name = cursor.fetchone()[0]

    print(f"✅ Successfully connected to database: {db_name}")

    # ✅ Clean up
    cursor.close()
    conn.close()
    print("🔒 Connection closed.")

except Exception as e:
    print(f"❌ Failed to connect to database: {e}")
