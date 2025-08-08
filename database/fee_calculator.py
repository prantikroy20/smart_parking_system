import os
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import get_connection

def calculate_fee(entry_time, exit_time, rate_per_hour=20.0):
    """
    Calculate parking fee based on entry and exit times.
    
    Args:
        entry_time: Datetime object representing entry time
        exit_time: Datetime object representing exit time
        rate_per_hour: Hourly rate for parking (default: 20.0)
        
    Returns:
        Calculated fee as a float rounded to 2 decimal places
    """
    if not isinstance(entry_time, datetime) or not isinstance(exit_time, datetime):
        raise ValueError("Entry and exit times must be datetime objects")
        
    if exit_time < entry_time:
        raise ValueError("Exit time cannot be earlier than entry time")
        
    # Calculate duration in hours
    duration_seconds = (exit_time - entry_time).total_seconds()
    duration_hours = duration_seconds / 3600
    
    # Calculate fee
    fee = round(duration_hours * rate_per_hour, 2)
    
    return fee

def get_vehicle_info(plate_number):
    """
    Get vehicle parking information from the database.
    
    Args:
        plate_number: License plate number to look up
        
    Returns:
        Dictionary with vehicle information or None if not found
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Query for the most recent entry for this plate number
        cursor.execute("""
            SELECT id, plate_number, slot_number, entry_time, exit_time, parking_fee
            FROM vehicle_parking_log
            WHERE plate_number = %s
            ORDER BY entry_time DESC
            LIMIT 1
        """, (plate_number,))
        
        row = cursor.fetchone()
        
        if row:
            return {
                'id': row[0],
                'plate_number': row[1],
                'slot_number': row[2],
                'entry_time': row[3],
                'exit_time': row[4],
                'parking_fee': row[5]
            }
        else:
            return None
            
    except Exception as e:
        print(f"[ERROR] Failed to get vehicle info: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def manually_update_exit_and_fee(plate_number, exit_time=None, rate_per_hour=20.0):
    """
    Manually update exit time and calculate fee for a vehicle.
    
    Args:
        plate_number: License plate number
        exit_time: Exit time as datetime (default: current time)
        rate_per_hour: Hourly rate for parking (default: 20.0)
        
    Returns:
        True if successful, False otherwise
    """
    if exit_time is None:
        exit_time = datetime.now()
        
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get the most recent entry without an exit time
        cursor.execute("""
            SELECT id, entry_time FROM vehicle_parking_log
            WHERE plate_number = %s AND exit_time IS NULL
            ORDER BY entry_time DESC
            LIMIT 1
        """, (plate_number,))
        
        row = cursor.fetchone()
        
        if row:
            log_id, entry_time = row
            
            # Calculate fee
            fee = calculate_fee(entry_time, exit_time, rate_per_hour)
            
            # Update record
            cursor.execute("""
                UPDATE vehicle_parking_log
                SET exit_time = %s, parking_fee = %s
                WHERE id = %s
            """, (exit_time, fee, log_id))
            
            conn.commit()
            print(f"[INFO] Updated exit time and fee for plate: {plate_number}")
            print(f"[INFO] Entry time: {entry_time}")
            print(f"[INFO] Exit time: {exit_time}")
            print(f"[INFO] Duration: {((exit_time - entry_time).total_seconds() / 3600):.2f} hours")
            print(f"[INFO] Fee: ${fee:.2f}")
            return True
        else:
            print(f"[WARN] No active parking record found for plate: {plate_number}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Failed to update exit time and fee: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

def main():
    """
    Interactive console for manual fee calculation and updates.
    """
    print("===== Parking Fee Calculator =====\n")
    
    while True:
        print("\nOptions:")
        print("1. Calculate fee for a vehicle")
        print("2. Manually update exit time and fee")
        print("3. View vehicle information")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ")
        
        if choice == '1':
            plate = input("Enter license plate number: ")
            info = get_vehicle_info(plate)
            
            if info and info['entry_time']:
                if info['exit_time']:
                    print(f"\nVehicle {plate} already has exit time recorded.")
                    print(f"Entry time: {info['entry_time']}")
                    print(f"Exit time: {info['exit_time']}")
                    print(f"Fee: ${info['parking_fee']}")
                else:
                    # Calculate fee based on current time
                    now = datetime.now()
                    fee = calculate_fee(info['entry_time'], now)
                    print(f"\nVehicle {plate} is still parked.")
                    print(f"Entry time: {info['entry_time']}")
                    print(f"Current time: {now}")
                    print(f"Duration so far: {((now - info['entry_time']).total_seconds() / 3600):.2f} hours")
                    print(f"Current fee: ${fee:.2f}")
            else:
                print(f"\nNo record found for vehicle {plate}")
                
        elif choice == '2':
            plate = input("Enter license plate number: ")
            use_current = input("Use current time for exit? (y/n): ").lower()
            
            if use_current == 'y':
                exit_time = datetime.now()
            else:
                date_str = input("Enter exit date (YYYY-MM-DD): ")
                time_str = input("Enter exit time (HH:MM): ")
                try:
                    exit_time = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
                except ValueError:
                    print("Invalid date/time format. Please use YYYY-MM-DD and HH:MM.")
                    continue
            
            rate = float(input("Enter hourly rate (default: 20.0): ") or "20.0")
            
            success = manually_update_exit_and_fee(plate, exit_time, rate)
            if success:
                print("\nExit time and fee updated successfully!")
                
        elif choice == '3':
            plate = input("Enter license plate number: ")
            info = get_vehicle_info(plate)
            
            if info:
                print("\nVehicle Information:")
                print(f"Plate Number: {info['plate_number']}")
                print(f"Slot Number: {info['slot_number']}")
                print(f"Entry Time: {info['entry_time']}")
                print(f"Exit Time: {info['exit_time'] or 'Still parked'}")
                print(f"Parking Fee: ${info['parking_fee']}")
            else:
                print(f"\nNo record found for vehicle {plate}")
                
        elif choice == '4':
            print("\nExiting Fee Calculator. Goodbye!")
            break
            
        else:
            print("\nInvalid choice. Please enter a number between 1 and 4.")

if __name__ == "__main__":
    main()