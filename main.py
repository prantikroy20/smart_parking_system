import cv2
import time
import logging
import argparse
from ultralytics import YOLO
from paddleocr import PaddleOCR
from lisence_detection.detect_plate_video import process_frame
from parking_detection.parking_detect import process_parking_lot_image
from database.crud import insert_parking_log, update_exit_time_and_fee, check_vehicle_entry

PARKING_IMAGE_PATH = "parking_detection/parking.jpg"  # Update with your parking lot image path

def entry_mode(sampling_time=5):
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("ParkingSystem")

    # Step 1: Get current vacant slots
    logger.info("🔎 Detecting vacant parking slots...")
    vacant_slots = process_parking_lot_image(PARKING_IMAGE_PATH)
    vacant_slots = sorted(set(vacant_slots), key=lambda x: int(x))
    logger.info(f"🅿️ Vacant slots: {vacant_slots}")

    # Step 2: Start video for license plate detection
    logger.info("🎥 Initializing webcam for license plate detection...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logger.error("❌ Unable to access camera.")
        return

    plate_model = YOLO("lisence_detection/best.pt")
    ocr = PaddleOCR(use_angle_cls=False, lang='en')
    allotted = False

    # Variables for tracking best detection
    best_plate = None
    best_confidence = 0.0
    plate_candidates = {}
    start_time = time.time()
    
    logger.info(f"📊 Sampling for {sampling_time} seconds to get best plate detection...")
    print(f"\nSampling for {sampling_time} seconds to get the most confident plate detection...")

    while not allotted:
        ret, frame = cap.read()
        if not ret:
            logger.warning("⚠️ Frame read failed.")
            break

        # Step 3: Detect license plates in the frame
        results = process_frame(frame, plate_model, ocr)
        
        # Track the best detection
        current_time = time.time()
        elapsed_time = current_time - start_time
        
        # Display remaining time on frame
        remaining = max(0, sampling_time - elapsed_time)
        cv2.putText(frame, f"Sampling: {remaining:.1f}s", (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Process detections and update candidates
        for plate_number, confidence in results:
            if confidence < 0.5:  # Filter very low confidence detections
                continue
                
            logger.info(f"🔍 Detected: {plate_number} (Conf: {confidence:.2f})")
            
            # Update plate candidates dictionary
            if plate_number in plate_candidates:
                # Keep track of highest confidence for this plate
                if confidence > plate_candidates[plate_number]:
                    plate_candidates[plate_number] = confidence
            else:
                plate_candidates[plate_number] = confidence
            
            # Update overall best plate if this is better
            if confidence > best_confidence:
                best_confidence = confidence
                best_plate = plate_number
                logger.info(f"📈 New best: {best_plate} (Conf: {best_confidence:.2f})")
        
        # Check if sampling time has elapsed
        if elapsed_time >= sampling_time and best_plate:
            logger.info(f"✅ Best plate after {sampling_time}s: {best_plate} (Conf: {best_confidence:.2f})")
            
            # Step 4: Allot the first vacant slot
            if vacant_slots:
                slot_number = vacant_slots[0]
                logger.info(f"🚗 Allotting slot {slot_number} to vehicle {best_plate}")

                # Step 5: Update the database
                insert_parking_log(best_plate, slot_number)
                logger.info(f"📝 Database updated: Plate={best_plate}, Slot={slot_number}")

                print(f"\nAllotted slot {slot_number} to vehicle {best_plate} (Confidence: {best_confidence:.2f})")
                allotted = True
            else:
                logger.warning("❌ No vacant slots available.")
                print("No vacant slots available.")
                allotted = True

        cv2.imshow("License Plate Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            logger.info("🛑 Terminating detection.")
            break

    cap.release()
    cv2.destroyAllWindows()

def exit_mode(rate_per_hour=20.0, sampling_time=5):
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("ParkingSystem")

    logger.info("🚗 Starting EXIT mode for vehicle departure...")
    logger.info(f"💰 Using hourly rate: ${rate_per_hour:.2f}")
    logger.info(f"📊 Using sampling time: {sampling_time} seconds")

    # Initialize camera and models
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logger.error("❌ Unable to access camera.")
        return

    plate_model = YOLO("lisence_detection/best.pt")
    ocr = PaddleOCR(use_angle_cls=False, lang='en')
    processed_plates = set()  # To avoid processing the same plate multiple times

    logger.info("📷 Camera initialized. Waiting for vehicles to exit...")
    print("\nEXIT MODE - Waiting for vehicles to exit...")
    print(f"Sampling for {sampling_time} seconds to get the most confident plate detection...")
    print("Press 'q' to quit")

    # Variables for confidence-based sampling
    sampling_active = False
    start_time = None
    plate_candidates = {}
    best_plate = None
    best_confidence = 0.0

    while True:
        ret, frame = cap.read()
        if not ret:
            logger.warning("⚠️ Frame read failed.")
            break

        # Detect license plates in the frame
        results = process_frame(frame, plate_model, ocr)
        
        # Check if we have any detections to start sampling
        if results and not sampling_active:
            sampling_active = True
            start_time = time.time()
            logger.info(f"🔍 Plate detected! Starting {sampling_time}s sampling period...")
            plate_candidates = {}
            best_plate = None
            best_confidence = 0.0
        
        # If we're in sampling mode, collect the best candidates
        if sampling_active:
            current_time = time.time()
            elapsed_time = current_time - start_time
            
            # Display remaining sampling time on frame
            remaining = max(0, sampling_time - elapsed_time)
            cv2.putText(frame, f"Sampling: {remaining:.1f}s", (10, 60), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            # Process each detected plate during sampling
            for plate_number, confidence in results:
                if confidence < 0.5:  # Filter very low confidence detections
                    continue
                    
                logger.info(f"🔍 Exit candidate: {plate_number} (Conf: {confidence:.2f})")
                
                # Update plate candidates dictionary
                if plate_number in plate_candidates:
                    # Keep track of highest confidence for this plate
                    if confidence > plate_candidates[plate_number]:
                        plate_candidates[plate_number] = confidence
                else:
                    plate_candidates[plate_number] = confidence
                
                # Update overall best plate if this is better
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_plate = plate_number
                    logger.info(f"📈 New best exit candidate: {best_plate} (Conf: {best_confidence:.2f})")
            
            # Check if sampling time has elapsed
            if elapsed_time >= sampling_time:
                sampling_active = False
                
                # Process the best plate if we found one with good confidence
                if best_plate and best_confidence >= 0.7 and best_plate not in processed_plates:
                    logger.info(f"✅ Best exit plate: {best_plate} (Conf: {best_confidence:.2f})")
                    
                    # First check if this vehicle has an entry record
                    has_entry, entry_time, slot_number = check_vehicle_entry(best_plate)
                    
                    if has_entry:
                        # Vehicle has an entry record, proceed with exit processing
                        success, fee, duration_hours = update_exit_time_and_fee(best_plate, rate_per_hour)
                        
                        if success:
                            logger.info(f"🚗 Vehicle {best_plate} exited from slot {slot_number}. Fee calculated: ${fee:.2f} for {duration_hours:.2f} hours")
                            print(f"\nVehicle {best_plate} exited from slot {slot_number} (Confidence: {best_confidence:.2f})")
                            print(f"Parking duration: {duration_hours:.2f} hours")
                            print(f"Parking fee: ${fee:.2f}")
                            
                            # Add exit info to the frame
                            cv2.putText(frame, f"Exit: {best_plate}", (10, 90), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                            cv2.putText(frame, f"Fee: ${fee:.2f}", (10, 120), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        else:
                            logger.warning(f"⚠️ Failed to update exit time for {best_plate}")
                    else:
                        # Vehicle does not have an entry record
                        logger.warning(f"⚠️ Vehicle {best_plate} has no entry record. Exit denied.")
                        print(f"\nVehicle {best_plate} has no entry record. Exit denied.")
                        
                        # Add warning to the frame
                        cv2.putText(frame, f"No entry record: {best_plate}", (10, 90), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        cv2.putText(frame, "EXIT DENIED", (10, 120), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    
                    processed_plates.add(best_plate)
                else:
                    logger.info("⚠️ No valid plate found during sampling period or plate already processed.")

        # Add exit mode indicator to the frame
        cv2.putText(frame, "EXIT MODE", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        cv2.imshow("Exit Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            logger.info("🛑 Terminating exit detection.")
            break

    cap.release()
    cv2.destroyAllWindows()

def main():
    parser = argparse.ArgumentParser(description='Automated Parking System')
    parser.add_argument('--exit-mode', action='store_true', help='Run in exit mode (default: entry mode)')
    parser.add_argument('--rate', type=float, default=20.0, help='Hourly parking rate for fee calculation (default: 20.0)')
    parser.add_argument('--sampling-time', type=float, default=5.0, 
                        help='Time in seconds to sample for best confidence detection (default: 5.0)')
    args = parser.parse_args()
    
    if args.exit_mode:
        exit_mode(rate_per_hour=args.rate, sampling_time=args.sampling_time)
    else:
        entry_mode(sampling_time=args.sampling_time)

if __name__ == "__main__":
    main()