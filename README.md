# Automated Parking System with License Plate Detection

This project implements an automated parking system that uses computer vision to detect license plates and manage parking slots. The system can detect vacant parking slots, recognize license plates of incoming vehicles, allocate parking slots, and calculate parking fees when vehicles exit.

## Features

- **License Plate Detection**: Uses YOLO object detection and PaddleOCR for text recognition
- **Parking Slot Detection**: Identifies vacant parking slots from an image
- **Database Management**: Tracks vehicle entry/exit times and calculates parking fees
- **GUI Interface**: Provides a user-friendly interface for managing the parking system
- **Automated Entry/Exit**: Processes vehicle entry and exit automatically

## Components

- **License Detection**: Detects license plates from video feed using YOLO and PaddleOCR
- **Parking Detection**: Identifies vacant parking slots using computer vision techniques
- **Database**: Stores parking records and manages vehicle data with support for SQLite, MySQL, and PostgreSQL
- **Main Application**: Integrates all components into a unified system
- **GUI Interface**: Provides a user-friendly way to manage parking records and settings

## System Integration

### License Plate Detection + Database

The license plate detection system integrates with the database by:
1. Detecting license plates in video frames
2. Extracting the plate number using OCR
3. Saving the plate number and assigned slot to the database

### Parking Detection + Database

The parking detection system integrates with the database by:
1. Detecting parking slots in images
2. Checking the database to determine if slots are occupied
3. Displaying the status of each parking slot (vacant or occupied)

### Main Application

The main application (`main.py`) ties everything together by:
1. Processing video input to detect vehicles and their license plates
2. Identifying available parking slots
3. Recording vehicle entry/exit times in the database
4. Calculating parking fees when vehicles exit

## Usage

### Prerequisites

- Python 3.8+
- OpenCV
- PyTorch
- PaddleOCR
- YOLO (Ultralytics)
- Database: SQLite (default), MySQL, or PostgreSQL

### System Requirements

- **CPU**: Intel Core i5 or equivalent (i7 recommended for better performance)
- **RAM**: Minimum 8GB (16GB recommended)
- **GPU**: NVIDIA GPU with CUDA support recommended for faster detection
- **Storage**: At least 2GB free space for the application and dependencies
- **Camera**: USB webcam or built-in camera for license plate detection
- **Internet**: Required for initial setup (downloading dependencies)

All dependencies are listed in the `requirements.txt` file and can be installed with pip.

### Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Configure database settings in `config/settings.py`
4. Initialize the database: `python database/init.py`

### Database Configuration

The system supports both SQLite (default), MySQL, and PostgreSQL databases. To configure your database:

1. Open `config/settings.py` and update the database settings:

```python
# For SQLite (default)
DATABASE = {
    'ENGINE': 'sqlite',
    'NAME': 'parking_system.db',
}

# For MySQL
# DATABASE = {
#     'ENGINE': 'mysql',
#     'NAME': 'vehicle_parking_log',
#     'USER': 'your_username',
#     'PASSWORD': 'your_password',
#     'HOST': 'localhost',
#     'PORT': '3306',
# }

# For PostgreSQL
# DATABASE = {
#     'ENGINE': 'postgresql',
#     'NAME': 'vehicle_parking_log',
#     'USER': 'your_username',
#     'PASSWORD': 'your_password',
#     'HOST': 'localhost',
#     'PORT': '5432',
# }
```

2. Initialize the database with the required tables:

```bash
python database/init.py
```

This will create the necessary tables for storing vehicle information, parking logs, and fee calculations.

### Running the System

#### Entry Mode (Default)

Detects incoming vehicles and assigns parking slots:

```bash
python main.py
```

This will start the system with the default camera (index 0) and use the default parking lot image and YOLO model. The system will display the video feed with detected license plates and parking slots.

#### Exit Mode

Records vehicle exits and calculates parking fees:

```bash
python main.py --exit-mode
```

In exit mode, the system will look for vehicles leaving the parking lot, identify their license plates, and calculate parking fees based on their entry time.

#### Additional Options

- `--parking-image PATH`: Specify a custom parking lot image (e.g., `--parking-image "parking_detection/parking.jpg"`)
- `--model PATH`: Specify a custom YOLO model path (e.g., `--model "lisence_detection/best.pt"`)
- `--camera INDEX`: Select a different camera (default: 0)
- `--no-display`: Run without displaying windows (headless mode)
- `--continuous`: Run in continuous mode to detect multiple vehicles

#### Examples

Run with a specific parking image and camera index:
```bash
python main.py --parking-image "parking_detection/parking.jpg" --camera 1
```

Run in exit mode with no display:
```bash
python main.py --exit-mode --no-display
```

Run with a custom model path:
```bash
python main.py --model "path/to/custom/model.pt"
```

### GUI Management

Launch the GUI interface for managing the parking system:

```bash
python database/gui_manager.py
```

The GUI allows you to:
- View all parking records
- Search for specific vehicles by license plate
- Manage parking fees and rates
- Generate reports on parking usage

## Project Structure

- `lisence_detection/`: License plate detection module
- `parking_detection/`: Parking slot detection module
- `database/`: Database management and GUI interface
- `config/`: Configuration settings
- `main.py`: Main application entry point
- `help.py`: Provides detailed usage instructions

## Troubleshooting

### Common Issues

1. **File Not Found Errors**
   - Ensure all paths are correctly specified, especially when using custom images or models
   - Use absolute paths if relative paths don't work

2. **Camera Access Issues**
   - If the default camera (index 0) doesn't work, try different indices (--camera 1, --camera 2)
   - Ensure your camera is properly connected and not being used by another application

3. **OCR or Detection Problems**
   - Adjust lighting conditions for better license plate recognition
   - Ensure the YOLO model file (`best.pt`) is in the correct location

4. **Database Connection Errors**
   - Check database configuration in `config/settings.py`
   - Ensure the database server is running
   - Run `python database/test_db_connection.py` to verify connectivity

### Getting Help

For more detailed instructions, run:

```bash
python help.py
```

This will display comprehensive information about all available commands and options.

## Future Improvements

- **Mobile App Integration**: Develop a mobile app for users to check parking availability
- **Payment Gateway**: Integrate with payment systems for automated fee collection
- **Multiple Camera Support**: Add support for monitoring multiple parking areas simultaneously
- **Cloud Database**: Implement cloud storage for parking records
- **Analytics Dashboard**: Create a dashboard for parking usage statistics and trends
- **Reservation System**: Allow users to reserve parking slots in advance

## Conclusion

This automated parking system provides a comprehensive solution for managing parking facilities using computer vision and database technologies. By automating the detection of license plates and parking slots, it reduces the need for manual intervention and improves the efficiency of parking management.

## License

This project is licensed under the MIT License - see the LICENSE file for details.#   s m a r t _ p a r k i n g _ s y s t e m  
 