import cv2
import torch
import numpy as np
from paddleocr import PaddleOCR
from ultralytics import YOLO
from database.crud import insert_parking_log
import logging
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.crud import insert_parking_log  # Now it should work
from datetime import datetime
# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_frame(frame, model, ocr, min_confidence=0.0, enhance_image=True):
    """
    Process a single video frame to detect license plates.
    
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
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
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
                    logger.info(f"⚠️ Low confidence detection: {cleaned_text} (Conf: {conf:.2f})")
                    continue
                
                logger.info(f"🔍 Plate detected: {cleaned_text} (Conf: {conf:.2f})")
                
                # Add to results
                results.append((cleaned_text, conf))
                
                # Draw text on frame with confidence
                text_to_display = f"{cleaned_text} ({conf:.2f})"
                cv2.putText(frame, text_to_display, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
            except Exception as e:
                logger.error(f"❌ OCR or processing error: {e}")
    
    return results

# This section is empty as we've moved the model loading to the main function

# Define parking slots (example: list of rectangles for each slot)
# Format: (slot_name, (x1, y1, x2, y2))
parking_slots = [
    ("Slot 1", (50, 100, 200, 200)),
    ("Slot 2", (250, 100, 400, 200)),
    ("Slot 3", (450, 100, 600, 200)),
]

# Main function for standalone execution
def main():
    # Track which slots are occupied
    occupied_slots = {}
    
    # Load models
    model = YOLO('best.pt')  # Update path if needed
    ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
    
        results = model(frame)
        for result in results:
            boxes = result.boxes.xyxy.cpu().numpy()
            for box in boxes:
                x1, y1, x2, y2 = [int(val) for val in box]
                plate_img = frame[y1:y2, x1:x2]

            # OCR on plate
            try:
                image_rgb = cv2.cvtColor(plate_img, cv2.COLOR_BGR2RGB)
                ocr_result = ocr.ocr(image_rgb)

                if not ocr_result or not ocr_result[0]:
                    logger.warning("⚠️ OCR returned no text")
                    continue

                text = ocr_result[0][0][1][0]
                logger.info(f"🔍 Plate detected: {text}")

                # Find which slot the car is in
                slot_found = False
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                for slot_name, (sx1, sy1, sx2, sy2) in parking_slots:
                    if sx1 <= center_x <= sx2 and sy1 <= center_y <= sy2:
                        logger.info(f"🚗 Vehicle {text} in {slot_name}")
                        if slot_name not in occupied_slots or occupied_slots[slot_name] != text:
                            insert_parking_log(text, slot_name)
                            occupied_slots[slot_name] = text
                        slot_found = True
                        break

                if not slot_found:
                    logger.info(f"🚙 Plate {text} not in any defined slot")

                # Draw rectangle and text
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, text, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            except Exception as e:
                logger.error(f"❌ OCR or processing error: {e}")

        # Draw parking slot boxes
        for slot_name, (sx1, sy1, sx2, sy2) in parking_slots:
            color = (0, 255, 0) if slot_name not in occupied_slots else (0, 0, 255)
            cv2.rectangle(frame, (sx1, sy1), (sx2, sy2), color, 2)
            cv2.putText(frame, slot_name, (sx1, sy1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        cv2.imshow('Live License Plate Detection', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# Run the main function if this script is executed directly
if __name__ == "__main__":
    main()
