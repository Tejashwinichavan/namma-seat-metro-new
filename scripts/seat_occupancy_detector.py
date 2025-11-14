import cv2
import json
import torch
import numpy as np
from ultralytics import YOLO
import os

# --- CONFIG ---
VIDEO_PATH = "videos/metro 3.mp4"           # change to metro 3.mp4 as needed
ROIS_PATH = "rois/metro 3_seat_rois.json"   # matching ROI file
OUTPUT_PATH = "outputs/metro3_out.mp4"

# --- Utility: IOU overlap function ---
def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    inter = max(0, xB - xA) * max(0, yB - yA)
    if inter == 0:
        return 0.0
    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    return inter / float(areaA + areaB - inter)

# --- Load ROIs ---
with open(ROIS_PATH, "r") as f:
    rois = json.load(f)

print(f"Loaded {len(rois)} seat ROIs")

# --- Load YOLO person detector ---
device = "cuda" if torch.cuda.is_available() else "cpu"
model = YOLO("yolov8n.pt").to(device)  # lightweight YOLO model

# --- Read video ---
cap = cv2.VideoCapture(VIDEO_PATH)
if not cap.isOpened():
    raise RuntimeError("❌ Could not open video.")

fps = int(cap.get(cv2.CAP_PROP_FPS))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
writer = cv2.VideoWriter(OUTPUT_PATH, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))

# --- Process video frame by frame ---
frame_idx = 0
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # YOLO expects RGB
    results = model.predict(source=frame, classes=[0], verbose=False, device=device)
    people = results[0].boxes.xyxy.cpu().numpy() if len(results) > 0 else []

    occupied_count = 0
    vacant_count = 0

    # --- Check each seat ROI ---
    for i, roi in enumerate(rois):
        (x1, y1), (x2, y2) = roi
        seat_box = [x1, y1, x2, y2]
        occupied = any(iou(seat_box, person_box) > 0.25 for person_box in people)

        if occupied:
            color = (0, 0, 255)  # Red
            label = f"Seat {i+1}: Occupied"
            occupied_count += 1
        else:
            color = (0, 255, 0)  # Green
            label = f"Seat {i+1}: Vacant"
            vacant_count += 1

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    # --- Show real-time seat count ---
    status_text = f"Occupied: {occupied_count} | Vacant: {vacant_count}"
    cv2.rectangle(frame, (10, 10), (320, 40), (50, 50, 50), -1)
    cv2.putText(frame, status_text, (20, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    writer.write(frame)
    cv2.imshow("Seat Occupancy Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    frame_idx += 1
    if frame_idx % 10 == 0:
        print(f"Processed {frame_idx} frames...")

cap.release()
writer.release()
cv2.destroyAllWindows()

print(f"✅ Done! Output saved to {OUTPUT_PATH}")
