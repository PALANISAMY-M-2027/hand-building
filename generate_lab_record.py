from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Page margins ──────────────────────────────────────────────────────────────
section = doc.sections[0]
section.top_margin    = Cm(2.5)
section.bottom_margin = Cm(2.5)
section.left_margin   = Cm(3.0)
section.right_margin  = Cm(2.0)

# ── Helpers ───────────────────────────────────────────────────────────────────
def set_font(run, name="Times New Roman", size=12, bold=False,
             italic=False, color=None):
    run.font.name  = name
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)

def heading(text, level=1, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    run = p.add_run(text)
    set_font(run, size=14 if level == 1 else 12, bold=True)
    return p

def body(text, indent=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.25)
    run = p.add_run(text)
    set_font(run)
    return p

def bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        r1 = p.add_run(bold_prefix + " ")
        set_font(r1, bold=True)
    r2 = p.add_run(text)
    set_font(r2)
    return p

def numbered(text, bold_prefix=None):
    p = doc.add_paragraph(style='List Number')
    if bold_prefix:
        r1 = p.add_run(bold_prefix + ": ")
        set_font(r1, bold=True)
    r2 = p.add_run(text)
    set_font(r2)
    return p

def code_block(lines):
    """Add a shaded code paragraph for each line."""
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent  = Cm(0.5)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after  = Pt(0)
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        # Light grey shading
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'),   'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'),  'F2F2F2')
        pPr.append(shd)

def section_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    set_font(run, size=13, bold=True, color=(0, 70, 127))
    # bottom border
    pPr = p._p.get_or_add_pPr()
    pb   = OxmlElement('w:pBdr')
    bot  = OxmlElement('w:bottom')
    bot.set(qn('w:val'),   'single')
    bot.set(qn('w:sz'),    '6')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), '00468B')
    pb.append(bot)
    pPr.append(pb)
    return p

# ═══════════════════════════════════════════════════════════════════════════════
#  TITLE PAGE
# ═══════════════════════════════════════════════════════════════════════════════
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("DEPARTMENT OF ARTIFICIAL INTELLIGENCE AND DATA SCIENCE")
set_font(r, size=14, bold=True)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("LAB RECORD")
set_font(r, size=16, bold=True)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Course Code : 23AD62C – Computer Vision")
set_font(r, size=13, bold=True)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(
    "Experiment Title : Real-Time Hand Gesture Recognition for\n"
    "3D Scene Interaction using MediaPipe & OpenCV"
)
set_font(r, size=12, bold=True)

doc.add_paragraph()

# Info table
tbl = doc.add_table(rows=4, cols=2)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl.style = 'Table Grid'
info = [
    ("Student Name", "________________________"),
    ("Register Number", "________________________"),
    ("Date of Experiment", "________________________"),
    ("Date of Submission", "________________________"),
]
for i, (k, v) in enumerate(info):
    tbl.rows[i].cells[0].text = k
    tbl.rows[i].cells[1].text = v
    for cell in tbl.rows[i].cells:
        for run in cell.paragraphs[0].runs:
            set_font(run, size=12)

doc.add_page_break()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — AIM
# ═══════════════════════════════════════════════════════════════════════════════
section_title("1.  AIM")
doc.add_paragraph()
body(
    "The aim of this experiment is to develop a real-time hand gesture recognition "
    "system using MediaPipe Hand Landmarker and OpenCV that can detect and classify "
    "hand gestures — namely Pinch, Fist, Point, and Palm — from live webcam input. "
    "The recognized gestures are used to interactively control a 3D virtual environment "
    "built with React Three Fiber, enabling users to place, color, delete, and draw 3D "
    "objects without any physical input device. The system leverages Exponential Moving "
    "Average (EMA) filtering and a debounce gesture buffer to ensure smooth, stable "
    "gesture detection in real time. A FastAPI server provides the backend, communicating "
    "gesture data to the browser frontend via Socket.IO WebSockets, demonstrating an "
    "end-to-end computer vision pipeline from pixel capture to interactive 3D rendering.",
    indent=True
)

doc.add_paragraph()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — ALGORITHM
# ═══════════════════════════════════════════════════════════════════════════════
section_title("2.  ALGORITHM")
doc.add_paragraph()

steps = [
    ("Step 1",
     "Initialize the webcam capture using OpenCV (cv2.VideoCapture) with DirectShow "
     "mode for Windows compatibility. If the camera fails to open, fall back to the "
     "default capture index."),
    ("Step 2",
     "Load the MediaPipe hand_landmarker.task model and configure HandLandmarkerOptions "
     "in VIDEO running mode with num_hands=1, and detection / tracking confidence "
     "thresholds set to 0.5."),
    ("Step 3",
     "For each captured frame: flip the image horizontally (mirror effect), convert "
     "BGR to RGB, wrap as mp.Image, and record the current timestamp in milliseconds."),
    ("Step 4",
     "Run detector.detect_for_video() to obtain 21 normalized (0–1) hand landmarks "
     "for the detected hand."),
    ("Step 5",
     "Extract key landmarks — Thumb Tip (4), Index Finger Tip (8), Wrist (0), "
     "Middle MCP (9)."),
    ("Step 6",
     "Compute hand_size = Euclidean distance from Wrist to Middle MCP. This value "
     "normalizes all subsequent distance measurements to be scale-invariant."),
    ("Step 7",
     "Classify the raw gesture using normalized ratios:\n"
     "  • Pinch  → pinch_ratio < 0.6   (thumb-to-index distance / hand_size)\n"
     "  • Fist   → avg_dist_ratio < 1.0  (mean fingertip-to-wrist / hand_size)\n"
     "  • Point  → other_avg_dist_ratio < 1.2 AND index_dist_ratio > 1.4\n"
     "  • Palm   → default (none of the above conditions met)"),
    ("Step 8",
     "Apply a Debounce Gesture Buffer of size 3 — a gesture is only confirmed "
     "when the last 3 consecutive frames independently agree on the same label."),
    ("Step 9",
     "Apply Exponential Moving Average (EMA) to the index fingertip X, Y, Z "
     "coordinates and hue with smoothing factor α = 0.3:\n"
     "  smoothed = smoothed × (1 − α) + raw × α"),
    ("Step 10",
     "Compute hand rotation angle using atan2(middle_mcp.y − wrist.y, "
     "middle_mcp.x − wrist.x) and map to a hue value in [0°, 360°] for "
     "dynamic color selection."),
    ("Step 11",
     "Emit the payload {gesture, x, y, z, hue, pinch_strength} to the React "
     "frontend via Socket.IO over WebSocket."),
    ("Step 12",
     "Frontend interprets gestures:\n"
     "  • Pinch → Place 3D shape at hand position\n"
     "  • Fist  → Delete nearest building / clear drawing canvas\n"
     "  • Point → Draw neon stroke (Draw Mode) or pick color (Build Mode)\n"
     "  • Palm  → Orbit / navigate the 3D camera"),
    ("Step 13",
     "Render landmark dots (cv2.circle) and drawn ink lines (cv2.line) on the "
     "OpenCV preview window and display with cv2.imshow."),
    ("Step 14",
     "Exit loop on 'q' key press; release camera and destroy all windows."),
]

for label, text in steps:
    p = doc.add_paragraph()
    r1 = p.add_run(label + ":  ")
    set_font(r1, bold=True)
    r2 = p.add_run(text)
    set_font(r2)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(4)

doc.add_paragraph()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — SOURCE CODE
# ═══════════════════════════════════════════════════════════════════════════════
section_title("3.  SOURCE CODE")
doc.add_paragraph()

# --- 3a. Python backend ---
p = doc.add_paragraph()
r = p.add_run("3a.  server/main.py  —  Python Backend (Hand Tracking & Gesture Recognition)")
set_font(r, size=11, bold=True, italic=True)

code_backend = [
    "import cv2",
    "import mediapipe as mp",
    "from mediapipe.tasks import python",
    "from mediapipe.tasks.python import vision",
    "import socketio, asyncio, math, time, os, sys",
    "from fastapi import FastAPI",
    "from fastapi.middleware.cors import CORSMiddleware",
    "from contextlib import asynccontextmanager",
    "",
    "MODEL_PATH = 'hand_landmarker.task'",
    "sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')",
    "",
    "async def background_worker():",
    "    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)",
    "    if not cap.isOpened():",
    "        cap = cv2.VideoCapture(0)",
    "        if not cap.isOpened():",
    "            print('CRITICAL: Failed to open camera.'); return",
    "",
    "    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)",
    "    options = vision.HandLandmarkerOptions(",
    "        base_options=base_options,",
    "        running_mode=vision.RunningMode.VIDEO,",
    "        num_hands=1,",
    "        min_hand_detection_confidence=0.5,",
    "        min_hand_presence_confidence=0.5,",
    "        min_tracking_confidence=0.5",
    "    )",
    "    detector = vision.HandLandmarker.create_from_options(options)",
    "",
    "    drawing_points = []",
    "    is_writing = False",
    "    smoothed_x = smoothed_y = smoothed_z = smoothed_hue = None",
    "    alpha = 0.3                          # EMA smoothing factor",
    "    gesture_buffer   = []",
    "    confirmed_gesture = 'palm'",
    "    GESTURE_BUFFER_SIZE = 3",
    "",
    "    while True:",
    "        success, img = cap.read()",
    "        if not success:",
    "            await asyncio.sleep(0.01); continue",
    "",
    "        img     = cv2.flip(img, 1)",
    "        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)",
    "        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)",
    "        timestamp = int(time.time() * 1000)",
    "        detection_result = detector.detect_for_video(mp_image, timestamp)",
    "",
    "        if not detection_result.hand_landmarks:",
    "            if is_writing:",
    "                drawing_points.append(None); is_writing = False",
    "",
    "        if detection_result.hand_landmarks:",
    "            for hand_landmarks in detection_result.hand_landmarks:",
    "                thumb_tip  = hand_landmarks[4]",
    "                index_tip  = hand_landmarks[8]",
    "                wrist      = hand_landmarks[0]",
    "                middle_mcp = hand_landmarks[9]",
    "",
    "                hand_size = math.sqrt((middle_mcp.x-wrist.x)**2 +",
    "                                      (middle_mcp.y-wrist.y)**2) + 1e-6",
    "",
    "                pinch_dist_raw = math.sqrt((thumb_tip.x-index_tip.x)**2 +",
    "                                           (thumb_tip.y-index_tip.y)**2)",
    "                pinch_ratio = pinch_dist_raw / hand_size",
    "",
    "                tips = [hand_landmarks[8], hand_landmarks[12],",
    "                        hand_landmarks[16], hand_landmarks[20]]",
    "                avg_dist_ratio = (sum([math.sqrt((t.x-wrist.x)**2 +",
    "                                   (t.y-wrist.y)**2) for t in tips])/4) / hand_size",
    "",
    "                index_dist_ratio = math.sqrt((index_tip.x-wrist.x)**2 +",
    "                                   (index_tip.y-wrist.y)**2) / hand_size",
    "                other_tips = [hand_landmarks[12],hand_landmarks[16],hand_landmarks[20]]",
    "                other_avg_dist_ratio = (sum([math.sqrt((t.x-wrist.x)**2 +",
    "                                     (t.y-wrist.y)**2) for t in other_tips])/3) / hand_size",
    "",
    "                raw_gesture = 'palm'",
    "                if pinch_ratio < 0.6:",
    "                    raw_gesture = 'pinch'",
    "                elif avg_dist_ratio < 1.0:",
    "                    raw_gesture = 'fist'",
    "                elif other_avg_dist_ratio < 1.2 and index_dist_ratio > 1.4:",
    "                    raw_gesture = 'point'",
    "",
    "                gesture_buffer.append(raw_gesture)",
    "                if len(gesture_buffer) > GESTURE_BUFFER_SIZE:",
    "                    gesture_buffer.pop(0)",
    "                if len(set(gesture_buffer)) == 1:",
    "                    confirmed_gesture = gesture_buffer[0]",
    "                gesture = confirmed_gesture",
    "",
    "                angle   = math.atan2(middle_mcp.y-wrist.y, middle_mcp.x-wrist.x)",
    "                raw_hue = (math.degrees(angle) + 180) % 360",
    "",
    "                if smoothed_x is None:",
    "                    smoothed_x,smoothed_y,smoothed_z = index_tip.x,index_tip.y,index_tip.z",
    "                    smoothed_hue = raw_hue",
    "                else:",
    "                    smoothed_x = smoothed_x*(1-alpha) + index_tip.x*alpha",
    "                    smoothed_y = smoothed_y*(1-alpha) + index_tip.y*alpha",
    "                    smoothed_z = smoothed_z*(1-alpha) + index_tip.z*alpha",
    "                    diff = (raw_hue - smoothed_hue + 180) % 360 - 180",
    "                    smoothed_hue = (smoothed_hue + diff*alpha) % 360",
    "",
    "                data = {'gesture':gesture,'x':smoothed_x,'y':smoothed_y,",
    "                        'z':smoothed_z,'pinch_strength':pinch_dist_raw,",
    "                        'hue':smoothed_hue}",
    "                await sio.emit('hand_data', data)",
    "",
    "                h, w, _ = img.shape",
    "                for lm in hand_landmarks:",
    "                    cx,cy = int(lm.x*w), int(lm.y*h)",
    "                    cv2.circle(img, (cx,cy), 3, (0,255,0), -1)",
    "",
    "                index_cx = int(index_tip.x*w)",
    "                index_cy = int(index_tip.y*h)",
    "                if gesture == 'point':",
    "                    drawing_points.append((index_cx, index_cy)); is_writing=True",
    "                elif gesture == 'fist':",
    "                    drawing_points.clear(); is_writing=False",
    "                elif is_writing:",
    "                    drawing_points.append(None); is_writing=False",
    "",
    "        for i in range(1, len(drawing_points)):",
    "            if drawing_points[i-1] is None or drawing_points[i] is None: continue",
    "            cv2.line(img, drawing_points[i-1], drawing_points[i], (255,0,0), 5)",
    "",
    "        cv2.imshow('AstroBuild Gesture Control', img)",
    "        if cv2.waitKey(1) & 0xFF == ord('q'): break",
    "        await asyncio.sleep(0.01)",
    "",
    "    cap.release(); cv2.destroyAllWindows()",
    "",
    "@asynccontextmanager",
    "async def lifespan(app):",
    "    task = asyncio.create_task(background_worker())",
    "    yield",
    "    task.cancel()",
    "    try: await task",
    "    except asyncio.CancelledError: pass",
    "",
    "app = FastAPI(lifespan=lifespan)",
    "socket_app = socketio.ASGIApp(sio, app)",
    "app.add_middleware(CORSMiddleware, allow_origins=['*'],",
    "    allow_credentials=True, allow_methods=['*'], allow_headers=['*'])",
    "",
    "@sio.event",
    "async def connect(sid, environ):",
    "    print(f'Socket connected: {sid}')",
    "",
    "if __name__ == '__main__':",
    "    import uvicorn",
    "    uvicorn.run(socket_app, host='127.0.0.1', port=5001)",
]
code_block(code_backend)

doc.add_paragraph()

# --- 3b. Experience.jsx ---
p = doc.add_paragraph()
r = p.add_run("3b.  client/src/components/Experience.jsx  —  3D Scene Component")
set_font(r, size=11, bold=True, italic=True)

code_experience = [
    "import { useMemo } from 'react'",
    "import { OrbitControls, ContactShadows,",
    "         Environment, Grid, Text } from '@react-three/drei'",
    "import { Bloom, EffectComposer,",
    "         Noise, Vignette } from '@react-three/postprocessing'",
    "import { Building } from './Building'",
    "",
    "export const Experience = ({ buildings, handPos, gesture, hue }) => {",
    "  const color = useMemo(() => `hsl(${hue}, 80%, 60%)`, [hue])",
    "  return (",
    "    <>",
    "      <color attach='background' args={['#050505']} />",
    "      <fog attach='fog' args={['#050505', 10, 20]} />",
    "      <OrbitControls makeDefault minPolarAngle={0}",
    "                     maxPolarAngle={Math.PI / 1.75} />",
    "      <Environment preset='city' />",
    "      <ambientLight intensity={0.2} />",
    "      <spotLight position={[10,10,10]} angle={0.15}",
    "                 penumbra={1} intensity={1} castShadow />",
    "      <Grid infiniteGrid fadeDistance={20} sectionColor='#222'",
    "            cellColor='#111' />",
    "      <ContactShadows position={[0,0,0]} opacity={0.4}",
    "                       scale={20} blur={2} />",
    "      {buildings.map((b, i) => (",
    "        <Building key={i} position={b.position} color={b.color}",
    "                  type={b.type} scale={b.scale} />",
    "      ))}",
    "      <group position={[handPos.x*10-5, 0, handPos.y*10-5]}>",
    "        <mesh position={[0, 0.5, 0]}>",
    "          <sphereGeometry args={[0.1, 16, 16]} />",
    "          <meshBasicMaterial color={color} />",
    "        </mesh>",
    "        {gesture === 'pinch' && (",
    "          <Building position={[0,0,0]} color={color}",
    "                    type='box' scale={0.5} />",
    "        )}",
    "        <pointLight intensity={1} color={color} distance={2} />",
    "      </group>",
    "      <Text position={[0,5,-5]} fontSize={0.5} color='white'",
    "            anchorX='center' anchorY='middle'>",
    "        ASTR0BUILD",
    "      </Text>",
    "      <EffectComposer disableNormalPass>",
    "        <Bloom luminanceThreshold={1.5} mipmapBlur",
    "               intensity={1.0} radius={0.4} />",
    "        <Noise opacity={0.05} />",
    "        <Vignette eskil={false} offset={0.1} darkness={1.1} />",
    "      </EffectComposer>",
    "    </>",
    "  )",
    "}",
]
code_block(code_experience)

doc.add_paragraph()

# --- 3c. Building.jsx ---
p = doc.add_paragraph()
r = p.add_run("3c.  client/src/components/Building.jsx  —  3D Shape Component")
set_font(r, size=11, bold=True, italic=True)

code_building = [
    "import { useRef } from 'react'",
    "import { useFrame } from '@react-three/fiber'",
    "import { MeshDistortMaterial } from '@react-three/drei'",
    "",
    "export const Building = ({ position, color, type='box', scale=1 }) => {",
    "  const meshRef = useRef()",
    "  useFrame((state) => {",
    "    const time = state.clock.getElapsedTime()",
    "    if (meshRef.current)",
    "      meshRef.current.position.y = position[1] +",
    "                                   Math.sin(time + position[0]) * 0.1",
    "  })",
    "  const getGeometry = () => {",
    "    switch (type) {",
    "      case 'cylinder':    return <cylinderGeometry args={[0.5,0.5,2,32]} />",
    "      case 'sphere':      return <sphereGeometry args={[0.6,32,32]} />",
    "      case 'cone':        return <coneGeometry args={[0.6,2,32]} />",
    "      case 'torus':       return <torusGeometry args={[0.5,0.25,16,64]} />",
    "      case 'torusKnot':   return <torusKnotGeometry args={[0.4,0.15,128,16]} />",
    "      case 'octahedron':  return <octahedronGeometry args={[0.7]} />",
    "      case 'dodecahedron':return <dodecahedronGeometry args={[0.6]} />",
    "      case 'tetrahedron': return <tetrahedronGeometry args={[0.8]} />",
    "      default:            return <boxGeometry args={[1,2,1]} />",
    "    }",
    "  }",
    "  return (",
    "    <group position={position}>",
    "      <mesh ref={meshRef} castShadow receiveShadow scale={scale}>",
    "        {getGeometry()}",
    "        <MeshDistortMaterial color={color} speed={2}",
    "          distort={0.2} roughness={0.1} metalness={0.8} />",
    "      </mesh>",
    "      <pointLight position={[0,1,0]} intensity={0.5}",
    "                  color={color} distance={3} />",
    "    </group>",
    "  )",
    "}",
]
code_block(code_building)

doc.add_paragraph()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 4 — OUTPUT
# ═══════════════════════════════════════════════════════════════════════════════
section_title("4.  OUTPUT")
doc.add_paragraph()

body(
    "Run the backend server using the command:  uvicorn main:socket_app --port 5001  "
    "and the frontend using:  npm run dev  inside the client directory. "
    "Open the browser at http://localhost:5173. The OpenCV window displays "
    "the live webcam feed with 21 green landmark points drawn on the detected hand "
    "and blue ink strokes traced during the Point gesture. The browser displays the "
    "interactive 3D scene with glowing shapes, bloom post-processing, and a dynamic "
    "neon hand-cursor."
)
doc.add_paragraph()

p = doc.add_paragraph()
r = p.add_run("Gesture–Action Mapping Table:")
set_font(r, bold=True)

out_table = doc.add_table(rows=5, cols=3)
out_table.style = 'Table Grid'
out_table.alignment = WD_TABLE_ALIGNMENT.CENTER

headers = ["Gesture", "Condition", "Action"]
for j, h in enumerate(headers):
    cell = out_table.rows[0].cells[j]
    cell.text = h
    for run in cell.paragraphs[0].runs:
        set_font(run, bold=True)

rows_data = [
    ("Pinch",  "Thumb-tip to index-tip ratio < 0.6",        "Place selected 3D shape at hand position"),
    ("Fist",   "Avg fingertip-to-wrist ratio < 1.0",        "Delete nearest building / Clear drawing canvas"),
    ("Point",  "Index extended, other fingers curled",       "Draw neon stroke (Draw Mode) / Pick color (Build Mode)"),
    ("Palm",   "Open hand — none of the above conditions",  "Orbit / navigate the 3D camera"),
]
for i, (g, c, a) in enumerate(rows_data):
    out_table.rows[i+1].cells[0].text = g
    out_table.rows[i+1].cells[1].text = c
    out_table.rows[i+1].cells[2].text = a

doc.add_paragraph()

p = doc.add_paragraph()
r = p.add_run("Output Image:")
set_font(r, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
# Bordered placeholder box for output image
tbl2 = doc.add_table(rows=1, cols=1)
tbl2.style = 'Table Grid'
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
cell = tbl2.rows[0].cells[0]
cell.width = Cm(14)
p2 = cell.paragraphs[0]
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = p2.add_run(
    "\n\n\n"
    "[Paste your actual output screenshot here]\n"
    "(OpenCV window showing hand landmarks + ink strokes)\n"
    "(Browser showing 3D glowing shapes with bloom effect)\n"
    "\n\n\n"
)
set_font(r2, size=11, italic=True, color=(128, 128, 128))

doc.add_paragraph()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — FUTURE WORK
# ═══════════════════════════════════════════════════════════════════════════════
section_title("5.  FUTURE WORK")
doc.add_paragraph()
body(
    "The current system demonstrates a strong foundation for touchless human-computer "
    "interaction using computer vision. However, several enhancements can be explored "
    "in future iterations. First, the gesture vocabulary can be expanded to include "
    "two-hand interactions, enabling scaling, rotating, or stretching of 3D objects "
    "by tracking the distance between both hands simultaneously. Second, integrating "
    "a deep learning-based gesture classifier — such as a trained LSTM or 1D CNN on "
    "landmark sequences — would allow recognition of more complex, dynamic gestures "
    "like swipes, circles, or custom symbols rather than relying purely on geometric "
    "thresholds. Third, Augmented Reality (AR) mode using a live camera background "
    "instead of a synthetic scene would make the experience more immersive and "
    "applicable to real-world architectural design tasks. Fourth, incorporating "
    "voice command fusion alongside gesture input could enable rich multi-modal "
    "interaction for enhanced control precision. Finally, deploying the system on "
    "an edge device such as a Raspberry Pi or NVIDIA Jetson Nano would enable "
    "portable, standalone use without a dedicated server, opening applications in "
    "kiosks, museums, education, and accessibility tools for differently-abled users.",
    indent=True
)

doc.add_paragraph()

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 6 — CONCLUSION
# ═══════════════════════════════════════════════════════════════════════════════
section_title("6.  CONCLUSION")
doc.add_paragraph()
body(
    "This experiment successfully demonstrated a real-time hand gesture recognition "
    "pipeline using MediaPipe Hand Landmarker, OpenCV, and a WebSocket-based React "
    "Three Fiber frontend. The system accurately classifies four distinct gestures — "
    "pinch, fist, point, and palm — using normalized landmark geometry, and applies "
    "Exponential Moving Average smoothing with a 3-frame debounce buffer to ensure "
    "stable, jitter-free interaction. The recognized gestures are mapped to meaningful "
    "3D actions: building placement, deletion, freehand drawing, and camera control, "
    "providing an intuitive and contactless interface. The integration of Socket.IO "
    "for real-time communication between the Python backend and the JavaScript frontend "
    "proved efficient with minimal latency. Post-processing effects such as Bloom, "
    "Noise, and Vignette were applied in the 3D scene to produce a visually compelling "
    "output. This experiment highlights the potential of computer vision-based gesture "
    "interfaces as a modern alternative to traditional input devices, with significant "
    "promise in applications such as architectural visualization, gaming, accessibility, "
    "and spatial computing.",
    indent=True
)

doc.add_paragraph()

# ── Signature line ────────────────────────────────────────────────────────────
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = p.add_run("Staff Signature: ________________________")
set_font(r, size=12)

# ── Save ──────────────────────────────────────────────────────────────────────
output_path = r"c:\Users\PALANISAMY.M\HAND_BUILDING\Lab_Record_23AD62C_Computer_Vision.docx"
doc.save(output_path)
print(f"SUCCESS: Document saved to {output_path}")
