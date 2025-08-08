# Parking System Database Management

This directory contains tools for managing the parking system database.

## Database Structure

The database uses MySQL with the following configuration:
- Host: localhost
- User: root
- Database: vehicle_parking_log
- Port: 3306

### Tables

#### vehicle_parking_log

| Column | Type | Description |
|--------|------|-------------|
| id | INT | Primary key, auto-increment |
| plate_number | VARCHAR(50) | License plate number |
| slot_number | VARCHAR(20) | Parking slot identifier |
| entry_time | DATETIME | Time when vehicle entered (default: current timestamp) |
| exit_time | DATETIME | Time when vehicle exited (NULL if still parked) |
| parking_fee | DECIMAL(10,2) | Calculated parking fee (default: 0.00) |

## Available Tools

### 1. Database Management Interface

Run the management interface to view and manage parking records:

```bash
python database/manage_parking.py
```

This interactive tool allows you to:
- View all parking records
- View currently parked vehicles
- Record vehicle exits and calculate fees

### 2. Query Records

To quickly view all records in the database:

```bash
python database/query_records.py
```

### 3. Test Database Connection

To test the database connection and initialize tables if needed:

```bash
python database/test_db_connection.py
```

## Integration with License Plate Detection

The license plate detection system (`lisence_detection/detect_plate.py`) integrates with this database by:

1. Detecting license plates in images
2. Extracting the plate number using OCR
3. Saving the plate number and assigned slot to the database

To run license plate detection with database integration:

```bash
python lisence_detection/detect_plate.py --image lisence_detection/car.jpg --model lisence_detection/best.pt --slot A1 --save-db
```

## Integration with Parking Detection

The parking detection system (`parking_detection/parking_detect.py`) integrates with this database by:

1. Detecting parking slots in images
2. Checking the database to determine if slots are occupied
3. Displaying the status of each parking slot

To run parking detection with database integration:

```bash
python parking_detection/parking_detect.py --image parking_detection/parking.jpg
```

Add the `--no-display` flag to skip displaying the image window (useful for headless environments).