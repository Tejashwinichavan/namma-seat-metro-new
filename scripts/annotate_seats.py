import cv2
import json
import os

# --- CONFIG ---
VIDEO_PATHS = [
    "videos/metro 2.mp4",  # path to your 2nd video
    "videos/metro 3.mp4"   # path to your 3rd video
]
OUTPUT_DIR = "rois"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def annotate_video(video_path):
    video_name = os.path.splitext(os.path.basename(video_path))[0]
    output_path = os.path.join(OUTPUT_DIR, f"{video_name}_seat_rois.json")

    cap = cv2.VideoCapture(video_path)
    success, frame = cap.read()
    if not success:
        raise RuntimeError(f"Couldn't read the first frame of {video_path}")

    rois = []
    clone = frame.copy()
    print(f"\n👉 Annotating {video_name}. Press ENTER when done selecting all seat regions.")

    # Use OpenCV ROI selector
    while True:
        r = cv2.selectROI(f"Select seats - {video_name}", frame)
        if sum(r) == 0:
            break
        x, y, w, h = r
        rois.append([(int(x), int(y)), (int(x + w), int(y + h))])
        cv2.rectangle(clone, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.imshow(f"Selected seats - {video_name}", clone)
        cv2.waitKey(500)

    cap.release()
    cv2.destroyAllWindows()

    # Save ROIs
    with open(output_path, "w") as f:
        json.dump(rois, f, indent=2)
    print(f"✅ Saved {len(rois)} seat ROIs to {output_path}")


# --- Run annotation for each video ---
for video_path in VIDEO_PATHS:
    if not os.path.exists(video_path):
        print(f"⚠️ Skipping {video_path} (file not found)")
        continue
    annotate_video(video_path)
