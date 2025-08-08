import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection
from database.crud import update_exit_time_and_fee

def view_all_records():
    """Display all parking records in the database"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM vehicle_parking_log")
        rows = cursor.fetchall()
        
        print("\n===== Parking Records =====")
        print("ID | Plate Number | Slot Number | Entry Time | Exit Time | Parking Fee")
        print("-" * 80)
        
        for row in rows:
            # Format the datetime objects for better readability
            entry_time = row[3].strftime('%Y-%m-%d %H:%M:%S') if row[3] else 'None'
            exit_time = row[4].strftime('%Y-%m-%d %H:%M:%S') if row[4] else 'None'
            
            print(f"{row[0]} | {row[1]} | {row[2]} | {entry_time} | {exit_time} | {row[5]}")
        
        cursor.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"[ERROR] Failed to query records: {e}")
        return []

def view_active_vehicles():
    """Display only vehicles currently parked (no exit time)"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM vehicle_parking_log WHERE exit_time IS NULL")
        rows = cursor.fetchall()
        
        print("\n===== Currently Parked Vehicles =====")
        print("ID | Plate Number | Slot Number | Entry Time | Duration")
        print("-" * 80)
        
        now = datetime.now()
        for row in rows:
            # Calculate duration
            entry_time = row[3]
            duration_seconds = (now - entry_time).total_seconds()
            hours = int(duration_seconds // 3600)
            minutes = int((duration_seconds % 3600) // 60)
            
            print(f"{row[0]} | {row[1]} | {row[2]} | {entry_time.strftime('%Y-%m-%d %H:%M:%S')} | {hours}h {minutes}m")
        
        cursor.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"[ERROR] Failed to query active vehicles: {e}")
        return []

def record_vehicle_exit(plate_number):
    """Record a vehicle's exit time and calculate parking fee"""
    try:
        update_exit_time_and_fee(plate_number)
        print(f"\n✅ Recorded exit for vehicle with plate number: {plate_number}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to record vehicle exit: {e}")
        return False

def main():
    while True:
        print("\n===== Parking Management System =====")
        print("1. View All Parking Records")
        print("2. View Currently Parked Vehicles")
        print("3. Record Vehicle Exit")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ")
        
        if choice == '1':
            view_all_records()
        elif choice == '2':
            view_active_vehicles()
        elif choice == '3':
            plate_number = input("Enter the plate number of the exiting vehicle: ")
            record_vehicle_exit(plate_number)
        elif choice == '4':
            print("Exiting the program...")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()