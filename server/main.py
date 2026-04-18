import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import socketio
import asyncio
import numpy as np
import math
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
import os
import time

# Diagnostic logging
print(f"Python: {sys.version}")
MODEL_PATH = "hand_landmarker.task"

# Check for model file
if not os.path.exists(MODEL_PATH):
    print(f"CRITICAL: Model file {MODEL_PATH} not found!")

# Initialize Socket.io
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')

async def background_worker():
    # Setup Camera
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("ERROR: Could not open camera with DSHOW. Trying default...")
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("CRITICAL: Failed to open camera.")
            return

    print("Camera worker started.")

    # Setup MediaPipe Tasks
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5
    )
    
    detector = vision.HandLandmarker.create_from_options(options)
    print("MediaPipe HandLandmarker initialized.")

    drawing_points = []
    is_writing = False

    # EMA and stability state
    smoothed_x = None
    smoothed_y = None
    smoothed_z = None
    smoothed_hue = None
    alpha = 0.3  # Smoothing factor (lower = smoother but more lag)
    
    gesture_buffer = []
    confirmed_gesture = "palm"
    GESTURE_BUFFER_SIZE = 3 # Frames required to confirm a gesture change

    while True:
        success, img = cap.read()
        if not success:
            await asyncio.sleep(0.01)
            continue
            
        img = cv2.flip(img, 1)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
        
        # Timestamp in ms for video mode
        timestamp = int(time.time() * 1000)
        
        # Perform detection
        detection_result = detector.detect_for_video(mp_image, timestamp)
        
        if not detection_result.hand_landmarks:
            if is_writing:
                drawing_points.append(None)
                is_writing = False

        if detection_result.hand_landmarks:
            for hand_landmarks in detection_result.hand_landmarks:
                # landmarks are normalized (0-1)
                thumb_tip = hand_landmarks[4]
                index_tip = hand_landmarks[8]
                wrist = hand_landmarks[0]
                middle_mcp = hand_landmarks[9]

                # Calculate hand size (reference length: wrist to middle MCP)
                hand_size = math.sqrt((middle_mcp.x - wrist.x)**2 + (middle_mcp.y - wrist.y)**2) + 1e-6

                # Pinch distance (normalized)
                pinch_dist_raw = math.sqrt((thumb_tip.x - index_tip.x)**2 + (thumb_tip.y - index_tip.y)**2)
                pinch_ratio = pinch_dist_raw / hand_size
                
                # Check for fist: distance of multiple tips to wrist
                tips = [hand_landmarks[8], hand_landmarks[12], hand_landmarks[16], hand_landmarks[20]]
                avg_dist_raw = sum([math.sqrt((t.x - wrist.x)**2 + (t.y - wrist.y)**2) for t in tips]) / 4
                avg_dist_ratio = avg_dist_raw / hand_size

                # Distances for point (writing) gesture
                index_dist_raw = math.sqrt((index_tip.x - wrist.x)**2 + (index_tip.y - wrist.y)**2)
                index_dist_ratio = index_dist_raw / hand_size
                
                other_tips = [hand_landmarks[12], hand_landmarks[16], hand_landmarks[20]]
                other_avg_dist_raw = sum([math.sqrt((t.x - wrist.x)**2 + (t.y - wrist.y)**2) for t in other_tips]) / 3
                other_avg_dist_ratio = other_avg_dist_raw / hand_size
                
                # Analyze Raw Gesture Space
                raw_gesture = "palm"
                if pinch_ratio < 0.6:  # Normalized threshold for pinch
                    raw_gesture = "pinch"
                elif avg_dist_ratio < 1.0: # Normalized threshold for fist (curled fingers close to wrist)
                    raw_gesture = "fist"
                elif other_avg_dist_ratio < 1.2 and index_dist_ratio > 1.4:
                    raw_gesture = "point"

                # Gesture Smoothing via Debounce Buffer
                gesture_buffer.append(raw_gesture)
                if len(gesture_buffer) > GESTURE_BUFFER_SIZE:
                    gesture_buffer.pop(0)
                
                if len(set(gesture_buffer)) == 1:
                    confirmed_gesture = gesture_buffer[0]
                gesture = confirmed_gesture

                # Rotation -> Color (Wrist to Middle MCP)
                angle = math.atan2(middle_mcp.y - wrist.y, middle_mcp.x - wrist.x)
                raw_hue = (math.degrees(angle) + 180) % 360

                # Apply Exponential Moving Average (EMA)
                if smoothed_x is None:
                    smoothed_x, smoothed_y, smoothed_z = index_tip.x, index_tip.y, index_tip.z
                    smoothed_hue = raw_hue
                else:
                    smoothed_x = smoothed_x * (1 - alpha) + index_tip.x * alpha
                    smoothed_y = smoothed_y * (1 - alpha) + index_tip.y * alpha
                    smoothed_z = smoothed_z * (1 - alpha) + index_tip.z * alpha
                    
                    # Handle hue wrap-around for smoothing
                    diff = (raw_hue - smoothed_hue + 180) % 360 - 180
                    smoothed_hue = (smoothed_hue + diff * alpha) % 360

                data = {
                    'gesture': gesture,
                    'x': smoothed_x,
                    'y': smoothed_y,
                    'z': smoothed_z,
                    'pinch_strength': pinch_dist_raw,
                    'hue': smoothed_hue
                }
                await sio.emit('hand_data', data)
                
                # Simple visualization (drawing circles on fingertips)
                h, w, _ = img.shape
                for lm in hand_landmarks:
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    cv2.circle(img, (cx, cy), 3, (0, 255, 0), -1)

                index_cx, index_cy = int(index_tip.x * w), int(index_tip.y * h)
                
                # Logic to write on screen
                if gesture == "point":
                    drawing_points.append((index_cx, index_cy))
                    is_writing = True
                elif gesture == "fist":
                    # Clear canvas when fist is closed
                    drawing_points.clear()
                    is_writing = False
                elif is_writing:
                    # Break the line if we stop pointing
                    drawing_points.append(None)
                    is_writing = False

        # Render the drawing on top of the webcam feed
        for i in range(1, len(drawing_points)):
            if drawing_points[i - 1] is None or drawing_points[i] is None:
                continue
            # Draw blue ink lines
            cv2.line(img, drawing_points[i - 1], drawing_points[i], (255, 0, 0), 5)

        cv2.imshow("AstroBuild Gesture Control", img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
        await asyncio.sleep(0.01)

    cap.release()
    cv2.destroyAllWindows()

@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = asyncio.create_task(background_worker())
    yield
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass

app = FastAPI(lifespan=lifespan)
socket_app = socketio.ASGIApp(sio, app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@sio.event
async def connect(sid, environ):
    print(f"Socket connected: {sid}")

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(socket_app, host="127.0.0.1", port=5001)
