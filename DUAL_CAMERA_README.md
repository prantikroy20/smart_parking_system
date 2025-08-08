# Dual Camera Parking System

This system connects two different camera paths for entry and exit detection of vehicles in a parking lot. It uses computer vision to detect license plates, manages parking slots, and calculates parking fees.

## Features

- **Simultaneous Entry and Exit Monitoring**: Uses two separate cameras to monitor vehicle entry and exit
- **Real-time License Plate Detection**: Uses YOLO and PaddleOCR for accurate license plate recognition
- **Automatic Database Updates**: Records entry times, exit times, and calculates parking fees
- **Entry Validation for Exit**: Verifies that vehicles exiting have a valid entry record
- **Confidence-based Sampling**: Uses a sampling period to get the most accurate license plate detection

## How It Works

### Entry Camera

1. Detects vacant parking slots from the parking lot image
2. Monitors vehicles entering the parking lot
3. Detects license plates with high confidence
4. Assigns a vacant slot to the vehicle
5. Records the entry time and slot number in the database

### Exit Camera

1. Monitors vehicles exiting the parking lot
2. Detects license plates with high confidence
3. Verifies that the vehicle has a valid entry record in the database
4. If valid, calculates the parking duration and fee
5. Updates the exit time and fee in the database
6. If invalid (no entry record), denies exit

## Usage

### Prerequisites

- Two cameras connected to the system (webcams, USB cameras, etc.)
- Python 3.8+ with required dependencies installed
- MySQL database configured (see `config/settings.py`)

### Running the System

```bash
python dual_camera_system.py --entry-camera 0 --exit-camera 1 --rate 20 --sampling-time 5
```

### Command-line Arguments

- `--entry-camera`: Camera index for entry detection (default: 0)
- `--exit-camera`: Camera index for exit detection (default: 1)
- `--rate`: Hourly parking rate for fee calculation (default: 20.0)
- `--sampling-time`: Time in seconds to sample for best confidence detection (default: 5.0)

## Camera Setup

### Physical Setup

1. **Entry Camera**: Position at the entrance of the parking lot to capture vehicles entering
2. **Exit Camera**: Position at the exit of the parking lot to capture vehicles leaving

### Camera Indices

The system uses camera indices to identify which camera to use for entry and exit:

- Camera index 0 is typically the built-in webcam on laptops
- Camera indices 1, 2, etc. are for external cameras connected via USB

You can specify which camera to use for entry and exit using the command-line arguments.

## Database Integration

The system integrates with the database to:

1. Record vehicle entry (plate number, slot number, entry time)
2. Verify vehicle entry before processing exit
3. Update exit time and calculate parking fee

## Troubleshooting

### Camera Access Issues

If you encounter issues accessing the cameras:

1. Verify that the cameras are properly connected
2. Check that the camera indices are correct
3. Ensure no other application is using the cameras

### License Plate Detection Issues

If license plate detection is not working properly:

1. Adjust the camera position for better angle and lighting
2. Increase the sampling time for more accurate detection
3. Ensure the YOLO model file (`lisence_detection/best.pt`) is present

## Extending the System

You can extend the system by:

1. Adding more cameras for multiple entry/exit points
2. Implementing a web interface for remote monitoring
3. Adding notification systems for alerts
4. Integrating with payment gateways for automated billing