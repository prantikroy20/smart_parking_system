from database.connection import get_connection  # ✅ Ensure connection import is correct
from datetime import datetime

def insert_parking_log(plate_number, slot_number):
    print(f"[DEBUG][crud.py] Received for DB insert: plate={plate_number}, slot={slot_number}")
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO vehicle_parking_log (plate_number, slot_number)
            VALUES (%s, %s)
        """, (plate_number, slot_number))
        conn.commit()
        cursor.close()
        conn.close()
        print(f"[DEBUG][crud.py] ✅ Inserted into DB successfully")
    except Exception as e:
        print(f"[ERROR][crud.py] ❌ DB insert failed: {e}")

def check_vehicle_entry(plate_number):
    """
    Check if a vehicle with the given plate number has an active entry record.
    
    Args:
        plate_number: The license plate number to check
        
    Returns:
        tuple: (exists, entry_time, slot_number) where:
            - exists: Boolean indicating if an active entry record exists
            - entry_time: The entry time if exists, None otherwise
            - slot_number: The slot number if exists, None otherwise
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, entry_time, slot_number FROM vehicle_parking_log
            WHERE plate_number = %s AND exit_time IS NULL
            ORDER BY entry_time DESC
            LIMIT 1
        """, (plate_number,))
        
        row = cursor.fetchone()
        
        if row:
            log_id, entry_time, slot_number = row
            print(f"[DEBUG][crud.py] ✅ Found active entry for plate: {plate_number}, slot: {slot_number}")
            return True, entry_time, slot_number
        else:
            print(f"[DEBUG][crud.py] ⚠️ No active entry found for plate: {plate_number}")
            return False, None, None
            
    except Exception as e:
        print(f"[ERROR][crud.py] ❌ Error checking vehicle entry: {e}")
        return False, None, None
    finally:
        cursor.close()
        conn.close()

def update_exit_time_and_fee(plate_number, rate_per_hour=20):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, entry_time FROM vehicle_parking_log
        WHERE plate_number = %s AND exit_time IS NULL
        ORDER BY entry_time DESC
        LIMIT 1
    """, (plate_number,))

    row = cursor.fetchone()

    if row:
        log_id, entry_time = row
        now = datetime.now()
        duration_hours = (now - entry_time).total_seconds() / 3600
        fee = round(duration_hours * rate_per_hour, 2)

        cursor.execute("""
            UPDATE vehicle_parking_log
            SET exit_time = NOW(), parking_fee = %s
            WHERE id = %s
        """, (fee, log_id))

        conn.commit()
        print(f"[DEBUG][crud.py] ✅ Updated exit time and fee for plate: {plate_number}")
        return True, fee, duration_hours
    else:
        print(f"[WARN][crud.py] ⚠️ No active log found for plate: {plate_number}")
        return False, 0, 0

    cursor.close()
    conn.close()