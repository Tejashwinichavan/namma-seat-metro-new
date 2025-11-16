import os
import asyncio
from pathlib import Path
from threading import Thread
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Make sure infer_and_stream.py exists and has infer_video function
from infer_and_stream import infer_video  

app = FastAPI()

# --------------------------
# CORS Middleware
# --------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Frontend origin, "*" allows all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------
# Paths
# --------------------------
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
VIDEOS_DIR = DATA_DIR / "videos"
SEAT_MAPS_DIR = DATA_DIR / "seat_maps"

# --------------------------
# In-memory state
# --------------------------
latest_states = {}     # latest seat states
clients = set()        # connected websocket clients

# --------------------------
# Root endpoint
# --------------------------
@app.get("/")
async def root():
    return {"status": "backend running"}

# --------------------------
# WebSocket endpoint
# --------------------------
@app.websocket("/ws/seat_states")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.add(websocket)
    print(f"[WS] Client connected: {websocket.client}")
    try:
        while True:
            await asyncio.sleep(1)
            if latest_states:
                await websocket.send_json({
                    "type": "seat_states",
                    "data": latest_states
                })
    except WebSocketDisconnect:
        clients.remove(websocket)
        print(f"[WS] Client disconnected: {websocket.client}")
    except Exception as e:
        print(f"[WS] Error: {e}")
        clients.discard(websocket)

# --------------------------
# Broadcast helper
# --------------------------
def broadcast(states: dict):
    """Send seat states to all connected WebSocket clients."""
    loop = asyncio.get_event_loop()
    for ws in list(clients):
        try:
            asyncio.run_coroutine_threadsafe(
                ws.send_json({"type": "seat_states", "data": states}),
                loop
            )
        except Exception as e:
            print(f"[WS] Broadcast error: {e}")

# --------------------------
# Start inference endpoint
# --------------------------
@app.post("/start_inference")
async def start_infer(background_tasks: BackgroundTasks):
    """Start inference on the first video in /data/videos"""
    def run():
        videos = [
            str(VIDEOS_DIR / f)
            for f in os.listdir(VIDEOS_DIR)
            if f.lower().endswith((".mp4", ".mov", ".avi"))
        ]
        if not videos:
            print(f"[Inference] No videos found in {VIDEOS_DIR}")
            return

        print(f"[Inference] Running on video: {videos[0]}")
        res = infer_video(
            videos[0],
            seat_map_file=str(SEAT_MAPS_DIR / "metro_cam_1.json"),
            camera_id="cam1",
            skip=5,
        )

        if res:
            last = res[-1]
            states = last.get("seats", {})
            global latest_states
            latest_states = states
            broadcast(states)
            print("[Inference] Broadcasted latest seat states")

    t = Thread(target=run, daemon=True)
    t.start()
    return {"started": True}

# --------------------------
# Run backend
# --------------------------
if __name__ == "__main__":
    # Ensure websockets support is installed:
    # pip install "uvicorn[standard]"
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
