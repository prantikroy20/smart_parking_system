import cv2
import torch
import numpy as np
from paddleocr import PaddleOCR
from ultralytics import YOLO
import logging
import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.crud import update_exit_time_and_fee, check_vehicle_entry
from datetime import datetime

# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_frame(frame, model, ocr, min_confidence=0.0, enhance_image=True):
    """
    Process a single video frame to detect license plates for exit.
    
    Args:
        frame: The video frame to process
        model: The YOLO model for license plate detection
        ocr: The PaddleOCR model for text recognition
        min_confidence: Minimum confidence threshold for returning results
        enhance_image: Whether to apply image enhancement for better OCR
        
    Returns:
        A list of tuples (plate_number, confidence)
    """
    results = []
    
    # Run YOLO detection
    detections = model(frame)
    
    for detection in detections:
        boxes = detection.boxes.xyxy.cpu().numpy()
        for box in boxes:
            x1, y1, x2, y2 = [int(val) for val in box]
            plate_img = frame[y1:y2, x1:x2]
            
            # Skip if plate image is too small
            if plate_img.shape[0] < 10 or plate_img.shape[1] < 10:
                continue
                
            # Draw rectangle around the plate
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red for exit
            
            # OCR on plate
            try:
                # Apply image enhancement if enabled
                if enhance_image and plate_img.size > 0:
                    # Convert to grayscale
                    gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
                    
                    # Apply adaptive thresholding
                    thresh = cv2.adaptiveThreshold(
                        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                        cv2.THRESH_BINARY_INV, 11, 2
                    )
                    
                    # Convert back to RGB for PaddleOCR
                    enhanced_img = cv2.cvtColor(thresh, cv2.COLOR_GRAY2RGB)
                    ocr_result = ocr.ocr(enhanced_img)
                    
                    # If enhanced OCR fails, try original image
                    if not ocr_result or not ocr_result[0]:
                        image_rgb = cv2.cvtColor(plate_img, cv2.COLOR_BGR2RGB)
                        ocr_result = ocr.ocr(image_rgb)
                else:
                    # Convert to RGB for PaddleOCR
                    image_rgb = cv2.cvtColor(plate_img, cv2.COLOR_BGR2RGB)
                    ocr_result = ocr.ocr(image_rgb)
                
                if not ocr_result or not ocr_result[0]:
                    logger.warning("⚠️ OCR returned no text")
                    continue
                
                text = ocr_result[0][0][1][0]
                conf = ocr_result[0][0][1][1]
                
                # Clean up the text (remove spaces, etc.)
                cleaned_text = text.strip().replace(" ", "").upper()
                
                # Filter out results below minimum confidence
                if conf < min_confidence:
                    logger.info(f"⚠️ Low confidence exit detection: {cleaned_text} (Conf: {conf:.2f})")
                    continue
                
                logger.info(f"🔍 Exit plate detected: {cleaned_text} (Conf: {conf:.2f})")
                
                # Add to results
                results.append((cleaned_text, conf))
                
                # Draw text on frame with confidence
                text_to_display = f"{cleaned_text} ({conf:.2f})"
                cv2.putText(frame, text_to_display, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)  # Red for exit
                
            except Exception as e:
                logger.error(f"❌ OCR or processing error: {e}")
    
    return results

# Main function for standalone execution
def main(rate_per_hour=20, sampling_time=5):
    # Load models
    model = YOLO('lisence_detection/best.pt')  # Use correct path to model file
    ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logger.error("❌ Unable to access camera.")
        return
    
    # Track processed plates to avoid multiple updates
    processed_plates = set()
    
    # Variables for confidence-based sampling
    sampling_active = False
    start_time = None
    plate_candidates = {}
    best_plate = None
    best_confidence = 0.0
    
    logger.info(f"📊 Using sampling time: {sampling_time} seconds")
    print(f"\nSampling for {sampling_time} seconds to get the most confident plate detection...")
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            logger.warning("⚠️ Frame read failed.")
            break
        
        # Process the frame to detect license plates with minimum confidence threshold
        plate_results = process_frame(frame, model, ocr, min_confidence=0.5, enhance_image=True)
        
        # Check if we have any detections to start sampling
        if plate_results and not sampling_active:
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
            for plate_number, confidence in plate_results:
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
                            processed_plates.add(best_plate)
                            
                            # Display fee calculation message on frame
                            cv2.putText(frame, f"Exit: {best_plate} (Slot: {slot_number})", (10, 30),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                            cv2.putText(frame, f"Fee: ${fee:.2f} ({duration_hours:.2f} hrs)", (10, 60),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                            
                            print(f"\nVehicle {best_plate} exited from slot {slot_number} (Confidence: {best_confidence:.2f})")
                            print(f"Parking duration: {duration_hours:.2f} hours")
                            print(f"Parking fee: ${fee:.2f}")
                        else:
                            logger.warning(f"⚠️ Failed to update exit time for {best_plate}")
                    else:
                        # Vehicle does not have an entry record
                        logger.warning(f"⚠️ Vehicle {best_plate} has no entry record. Exit denied.")
                        
                        # Display warning message on frame
                        cv2.putText(frame, f"No entry record: {best_plate}", (10, 30),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        cv2.putText(frame, "EXIT DENIED", (10, 60),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        
                        print(f"\nVehicle {best_plate} has no entry record. Exit denied.")
                else:
                    logger.info("⚠️ No valid plate found during sampling period or plate already processed.")
        
        # Add instructions on the frame
        cv2.putText(frame, "EXIT MODE - Press 'q' to quit", (10, frame.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Display the frame
        cv2.imshow('Exit License Plate Detection', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()

# Parse command line arguments
def parse_args():
    import argparse
    parser = argparse.ArgumentParser(description='License Plate Exit Detection')
    parser.add_argument('--rate', type=float, default=20.0,
                        help='Hourly parking rate for fee calculation (default: 20.0)')
    parser.add_argument('--camera', type=int, default=0,
                        help='Camera index (default: 0)')
    parser.add_argument('--sampling-time', type=float, default=5.0,
                        help='Time in seconds to sample for best confidence detection (default: 5.0)')
    return parser.parse_args()

# Run the main function if this script is executed directly
if __name__ == "__main__":
    args = parse_args()
    main(rate_per_hour=args.rate, sampling_time=args.sampling_time)