import cv2
import numpy as np
import argparse
import os

try:
    from paddleocr import PaddleOCR
except ImportError as e:
    print("❌ Error importing paddleocr:", e)
    exit(1)

ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)

def process_parking_lot_image(image_path):
    if not os.path.exists(image_path):
        print(f"❌ Image file not found: {image_path}")
        return []

    image = cv2.imread(image_path)
    if image is None:
        print("❌ Failed to load image.")
        return []

    print(f"📸 Loaded image: {image_path} with shape: {image.shape}")

    results = ocr.ocr(image)[0]
    detected_slots = []

    for res in results:
        text, confidence = res[1][0], res[1][1]

        if confidence > 0.5 and text.strip().isdigit():
            x1, y1 = map(int, res[0][0])
            x2, y2 = map(int, res[0][2])
            cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(image, text, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            detected_slots.append(text)
            print(f"🧾 Detected: '{text}' (Conf: {confidence:.2f}) at ({x1}, {y1})")

    output_path = "annotated_parking_lot.jpg"
    cv2.imwrite(output_path, image)
    print(f"\n✅ Annotated image saved as: {output_path}")

    cv2.imshow("Parking Lot OCR", image)
    print("🖼️ Press any key to close the window...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    return detected_slots


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Detect parking slot numbers from full image")
    parser.add_argument("--image", required=True, help="Path to image (e.g., parking.jpg)")
    args = parser.parse_args()

    slots = process_parking_lot_image(args.image)

    print("\n🅿️ Detected Slot Numbers:")
    if slots:
        for s in sorted(set(slots), key=lambda x: int(x)):
            print(f"   ➤ {s}")
    else:
        print("   ❌ No numbers detected.")
