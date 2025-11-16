import os
import cv2
from shapely.geometry import Point, Polygon
from ultralytics import YOLO

from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
FRAMES_DIR = DATA_DIR / "frames"
SEAT_MAPS_DIR = DATA_DIR / "seat_maps"
VIDEO_DIR = DATA_DIR / "videos"

# make sure frames folder exists
FRAMES_DIR.mkdir(parents=True, exist_ok=True)


def load_seat_map(seat_map_file):
    """Load seat map polygons from JSON."""
    import json
    with open(seat_map_file, "r") as f:
        data = json.load(f)

    seats = []
    for s in data["seats"]:
        poly = Polygon(s["polygon"])
        seats.append({"id": s["id"], "poly": poly})

    return seats


def infer_video(video_path, seat_map_file=None, camera_id="cam1", skip=5):
    """Runs YOLO on video and returns list of frame results."""

    print("Loading YOLO model...")
    model = YOLO("yolov8n.pt")   # <-- make sure this is in project root

    seats = load_seat_map(seat_map_file) if seat_map_file else None

    cap = cv2.VideoCapture(video_path)
    i = 0
    frame_idx = 0
    results_list = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if i % skip != 0:
            i += 1
            continue

        # save frame
        frame_name = f"{camera_id}_frame_{frame_idx:06d}.jpg"
        frame_path = FRAMES_DIR / frame_name
        cv2.imwrite(str(frame_path), frame)

        # run YOLO inference
        results = model(frame)

        detections = []
        for box in results[0].boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2

            detections.append({
                "bbox": [x1, y1, x2, y2],
                "conf": conf,
                "cls": cls,
                "center": [cx, cy]
            })

        # seat assignment
        seat_states = {}
        if seats:
            for s in seats:
                seat_states[s["id"]] = "empty"

            for d in detections:
                pt = Point(d["center"])
                for s in seats:
                    if s["poly"].contains(pt):
                        seat_states[s["id"]] = "occupied"

        results_list.append({
            "frame": frame_name,
            "detections": detections,
            "seats": seat_states
        })

        frame_idx += 1
        i += 1

    cap.release()
    return results_list


# quick standalone test
if __name__ == "__main__":
    videos = [
        os.path.join(VIDEO_DIR, f)
        for f in os.listdir(VIDEO_DIR)
        if f.lower().endswith((".mp4", ".mov", ".avi"))
    ]

    if not videos:
        print("No videos found in", VIDEO_DIR)
    else:
        seat_map_file = SEAT_MAPS_DIR / "metro_cam_1.json"
        res = infer_video(videos[0], seat_map_file=str(seat_map_file), camera_id="cam1", skip=5)
        print("Processed", len(res), "frames")
