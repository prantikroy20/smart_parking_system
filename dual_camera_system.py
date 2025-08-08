import cv2
import time
import logging
import argparse
import threading
from ultralytics import YOLO
from paddleocr import PaddleOCR
from lisence_detection.detect_plate_video import process_frame
from parking_detection.parking_detect import process_parking_lot_image
from database.crud import insert_parking_log, update_exit_time_and_fee, check_vehicle_entry

PARKING_IMAGE_PATH = "parking_detection/parking.jpg"  # Update with your parking lot image path

# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DualCameraSystem")

class EntryCamera:
    def __init__(self, camera_index=0, sampling_time=5):
        self.camera_index = camera_index
        self.sampling_time = sampling_time
        self.running = False
        self.thread = None
        
        # Initialize models
        self.plate_model = YOLO("lisence_detection/best.pt")
        self.ocr = PaddleOCR(use_angle_cls=False, lang='en')
        
        # Get vacant slots
        logger.info("🔎 Detecting vacant parking slots...")
        self.vacant_slots = process_parking_lot_image(PARKING_IMAGE_PATH)
        self.vacant_slots = sorted(set(self.vacant_slots), key=lambda x: int(x))
        logger.info(f"🅿️ Vacant slots: {self.vacant_slots}")
    
    def start(self):
        """Start the entry camera in a separate thread"""
        if self.thread is not None and self.thread.is_alive():
            logger.warning("Entry camera is already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self.run)
        self.thread.daemon = True
        self.thread.start()
        logger.info("🎥 Entry camera started")
    
    def stop(self):
        """Stop the entry camera thread"""
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            logger.info("🛑 Entry camera stopped")
    
    def run(self):
        """Main entry camera processing loop"""
        # Initialize webcam
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            logger.error(f"❌ Unable to access entry camera at index {self.camera_index}")
            return
        
        # Variables for tracking best detection
        best_plate = None
        best_confidence = 0.0
        plate_candidates = {}
        start_time = time.time()
        sampling_active = True
        
        logger.info(f"📊 Sampling for {self.sampling_time} seconds to get best plate detection...")
        print(f"\nEntry Camera: Sampling for {self.sampling_time} seconds to get the most confident plate detection...")
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                logger.warning("⚠️ Entry camera frame read failed.")
                break
            
            # Detect license plates in the frame
            results = process_frame(frame, self.plate_model, self.ocr)
            
            # Track the best detection during sampling period
            current_time = time.time()
            elapsed_time = current_time - start_time
            
            # Display remaining time on frame during sampling
            if sampling_active:
                remaining = max(0, self.sampling_time - elapsed_time)
                cv2.putText(frame, f"Entry Sampling: {remaining:.1f}s", (10, 30), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # Process detections and update candidates
                for plate_number, confidence in results:
                    if confidence < 0.5:  # Filter very low confidence detections
                        continue
                        
                    logger.info(f"🔍 Entry detected: {plate_number} (Conf: {confidence:.2f})")
                    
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
                        logger.info(f"📈 New best entry: {best_plate} (Conf: {best_confidence:.2f})")
                
                # Check if sampling time has elapsed
                if elapsed_time >= self.sampling_time:
                    sampling_active = False
                    
                    # Process the best plate if we found one with good confidence
                    if best_plate and best_confidence >= 0.7:
                        logger.info(f"✅ Best entry plate after {self.sampling_time}s: {best_plate} (Conf: {best_confidence:.2f})")
                        
                        # Allot the first vacant slot if available
                        if self.vacant_slots:
                            slot_number = self.vacant_slots[0]
                            logger.info(f"🚗 Allotting slot {slot_number} to vehicle {best_plate}")
                            
                            # Update the database
                            insert_parking_log(best_plate, slot_number)
                            logger.info(f"📝 Database updated: Plate={best_plate}, Slot={slot_number}")
                            
                            print(f"\nAllotted slot {slot_number} to vehicle {best_plate} (Confidence: {best_confidence:.2f})")
                            
                            # Remove the allocated slot from vacant slots
                            self.vacant_slots.remove(slot_number)
                            
                            # Reset for next vehicle
                            best_plate = None
                            best_confidence = 0.0
                            plate_candidates = {}
                            sampling_active = True
                            start_time = time.time()
                        else:
                            logger.warning("❌ No vacant slots available.")
                            print("No vacant slots available.")
                            # Reset for next attempt after a delay
                            time.sleep(5)  # Wait 5 seconds before trying again
                            sampling_active = True
                            start_time = time.time()
                    else:
                        logger.info("⚠️ No valid plate found during sampling period.")
                        # Reset for next attempt
                        sampling_active = True
                        start_time = time.time()
            else:
                # Display entry mode indicator when not sampling
                cv2.putText(frame, "ENTRY MODE - Waiting for vehicle", (10, 30), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Display the frame
            cv2.imshow("Entry Camera", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        # Clean up
        cap.release()
        cv2.destroyAllWindows()

class ExitCamera:
    def __init__(self, camera_index=1, rate_per_hour=20.0, sampling_time=5):
        self.camera_index = camera_index
        self.rate_per_hour = rate_per_hour
        self.sampling_time = sampling_time
        self.running = False
        self.thread = None
        
        # Initialize models
        self.plate_model = YOLO("lisence_detection/best.pt")
        self.ocr = PaddleOCR(use_angle_cls=False, lang='en')
        self.processed_plates = set()  # To avoid processing the same plate multiple times
    
    def start(self):
        """Start the exit camera in a separate thread"""
        if self.thread is not None and self.thread.is_alive():
            logger.warning("Exit camera is already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self.run)
        self.thread.daemon = True
        self.thread.start()
        logger.info("🎥 Exit camera started")
    
    def stop(self):
        """Stop the exit camera thread"""
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            logger.info("🛑 Exit camera stopped")
    
    def run(self):
        """Main exit camera processing loop"""
        # Initialize webcam
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            logger.error(f"❌ Unable to access exit camera at index {self.camera_index}")
            return
        
        logger.info("📷 Exit camera initialized. Waiting for vehicles to exit...")
        print(f"\nEXIT CAMERA - Waiting for vehicles to exit...")
        print(f"Sampling for {self.sampling_time} seconds to get the most confident plate detection...")
        
        # Variables for confidence-based sampling
        sampling_active = False
        start_time = None
        plate_candidates = {}
        best_plate = None
        best_confidence = 0.0
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                logger.warning("⚠️ Exit camera frame read failed.")
                break
            
            # Detect license plates in the frame
            results = process_frame(frame, self.plate_model, self.ocr)
            
            # Check if we have any detections to start sampling
            if results and not sampling_active:
                sampling_active = True
                start_time = time.time()
                logger.info(f"🔍 Exit plate detected! Starting {self.sampling_time}s sampling period...")
                plate_candidates = {}
                best_plate = None
                best_confidence = 0.0
            
            # If we're in sampling mode, collect the best candidates
            if sampling_active:
                current_time = time.time()
                elapsed_time = current_time - start_time
                
                # Display remaining sampling time on frame
                remaining = max(0, self.sampling_time - elapsed_time)
                cv2.putText(frame, f"Exit Sampling: {remaining:.1f}s", (10, 60), 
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
                if elapsed_time >= self.sampling_time:
                    sampling_active = False
                    
                    # Process the best plate if we found one with good confidence
                    if best_plate and best_confidence >= 0.7 and best_plate not in self.processed_plates:
                        logger.info(f"✅ Best exit plate: {best_plate} (Conf: {best_confidence:.2f})")
                        
                        # First check if this vehicle has an entry record
                        has_entry, entry_time, slot_number = check_vehicle_entry(best_plate)
                        
                        if has_entry:
                            # Vehicle has an entry record, proceed with exit processing
                            success, fee, duration_hours = update_exit_time_and_fee(best_plate, self.rate_per_hour)
                            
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
                        
                        self.processed_plates.add(best_plate)
                    else:
                        logger.info("⚠️ No valid plate found during sampling period or plate already processed.")
            
            # Add exit mode indicator to the frame
            cv2.putText(frame, "EXIT CAMERA", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # Display the frame
            cv2.imshow("Exit Camera", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        # Clean up
        cap.release()
        cv2.destroyAllWindows()

class DualCameraSystem:
    def __init__(self, entry_camera_index=0, exit_camera_index=1, rate_per_hour=20.0, sampling_time=5):
        self.entry_camera = EntryCamera(camera_index=entry_camera_index, sampling_time=sampling_time)
        self.exit_camera = ExitCamera(camera_index=exit_camera_index, rate_per_hour=rate_per_hour, sampling_time=sampling_time)
    
    def start(self):
        """Start both entry and exit cameras"""
        logger.info("🚀 Starting dual camera system...")
        self.entry_camera.start()
        self.exit_camera.start()
        
        # Keep the main thread alive
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            logger.info("👋 Shutting down dual camera system...")
            self.stop()
    
    def stop(self):
        """Stop both entry and exit cameras"""
        self.entry_camera.stop()
        self.exit_camera.stop()
        logger.info("✅ Dual camera system stopped")

def parse_args():
    parser = argparse.ArgumentParser(description='Dual Camera Parking System')
    parser.add_argument('--entry-camera', type=int, default=0, help='Camera index for entry detection (default: 0)')
    parser.add_argument('--exit-camera', type=int, default=1, help='Camera index for exit detection (default: 1)')
    parser.add_argument('--rate', type=float, default=20.0, help='Hourly parking rate for fee calculation (default: 20.0)')
    parser.add_argument('--sampling-time', type=float, default=5.0, 
                        help='Time in seconds to sample for best confidence detection (default: 5.0)')
    return parser.parse_args()

def main():
    args = parse_args()
    
    print("\n🚗 Dual Camera Parking System 🚗")
    print("=================================")
    print(f"Entry Camera: {args.entry_camera}")
    print(f"Exit Camera: {args.exit_camera}")
    print(f"Hourly Rate: ${args.rate:.2f}")
    print(f"Sampling Time: {args.sampling_time} seconds")
    print("\nPress Ctrl+C to exit")
    
    system = DualCameraSystem(
        entry_camera_index=args.entry_camera,
        exit_camera_index=args.exit_camera,
        rate_per_hour=args.rate,
        sampling_time=args.sampling_time
    )
    system.start()

if __name__ == "__main__":
    main()