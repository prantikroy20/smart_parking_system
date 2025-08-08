#!/usr/bin/env python

import argparse
import os
import sys

def print_header():
    print("\n🚗 AUTOMATED PARKING SYSTEM - HELP 🚗")
    print("====================================\n")

def print_usage():
    print("USAGE INSTRUCTIONS:\n")
    print("1. ENTRY MODE (Default)")
    print("   Detects incoming vehicles and assigns parking slots")
    print("   Command: python main.py\n")
    
    print("2. EXIT MODE")
    print("   Records vehicle exits and calculates parking fees")
    print("   Command: python main.py --exit-mode\n")
    
    print("3. GUI MANAGEMENT")
    print("   Opens a graphical interface for managing the parking system")
    print("   Command: python database/gui_manager.py\n")

def print_options():
    print("AVAILABLE OPTIONS:\n")
    print("  --parking-image PATH  Specify a custom parking lot image")
    print("                        Default: parking_detection/parking.jpg\n")
    
    print("  --model PATH         Specify a custom YOLO model path")
    print("                        Default: lisence_detection/best.pt\n")
    
    print("  --camera INDEX       Select a different camera")
    print("                        Default: 0 (first webcam)\n")
    
    print("  --no-display         Run without displaying windows (headless mode)\n")
    
    print("  --continuous         Run in continuous mode to detect multiple vehicles\n")
    
    print("  --exit-mode          Run in exit mode to record vehicle exits\n")

def print_examples():
    print("EXAMPLES:\n")
    print("  # Run in entry mode with default settings")
    print("  python main.py\n")
    
    print("  # Run in exit mode")
    print("  python main.py --exit-mode\n")
    
    print("  # Run with a custom parking image and model")
    print("  python main.py --parking-image custom_parking.jpg --model custom_model.pt\n")
    
    print("  # Run in continuous mode (detect multiple vehicles)")
    print("  python main.py --continuous\n")
    
    print("  # Run in headless mode (no display windows)")
    print("  python main.py --no-display\n")

def print_troubleshooting():
    print("TROUBLESHOOTING:\n")
    print("  1. If the system cannot detect license plates:")
    print("     - Ensure proper lighting conditions")
    print("     - Adjust the camera position")
    print("     - Check if the YOLO model file exists\n")
    
    print("  2. If the system cannot detect parking slots:")
    print("     - Ensure the parking image is clear")
    print("     - Check if the parking image file exists\n")
    
    print("  3. Database connection issues:")
    print("     - Check database settings in config/settings.py")
    print("     - Run database/test_db_connection.py to verify connection\n")

def main():
    parser = argparse.ArgumentParser(description="Help for Automated Parking System")
    parser.add_argument("--topic", choices=["usage", "options", "examples", "troubleshooting", "all"],
                        default="all", help="Specific help topic")
    args = parser.parse_args()
    
    print_header()
    
    if args.topic == "usage" or args.topic == "all":
        print_usage()
        if args.topic != "all":
            return
    
    if args.topic == "options" or args.topic == "all":
        print_options()
        if args.topic != "all":
            return
    
    if args.topic == "examples" or args.topic == "all":
        print_examples()
        if args.topic != "all":
            return
    
    if args.topic == "troubleshooting" or args.topic == "all":
        print_troubleshooting()

if __name__ == "__main__":
    main()