import React, { useState, useEffect, useRef, useCallback } from 'react'
import { Canvas } from '@react-three/fiber'
import { io } from 'socket.io-client'
import { Experience } from './components/Experience'
import { Hand, Palette, Box, Circle, Cylinder, Triangle, Hexagon, Layers, Star, Zap, PenLine, Eraser } from 'lucide-react'

const SHAPES = [
  { id: 'box',         label: 'Box',      icon: Box },
  { id: 'sphere',      label: 'Sphere',   icon: Circle },
  { id: 'cylinder',    label: 'Cylinder', icon: Cylinder },
  { id: 'cone',        label: 'Cone',     icon: Triangle },
  { id: 'torus',       label: 'Torus',    icon: Circle },
  { id: 'torusKnot',   label: 'Knot',     icon: Zap },
  { id: 'octahedron',  label: 'Octa',     icon: Hexagon },
  { id: 'dodecahedron',label: 'Dodeca',   icon: Star },
  { id: 'tetrahedron', label: 'Tetra',    icon: Layers },
]

const COLORS = [
  { h: 0,   label: 'Red' },
  { h: 15,  label: 'Ember' },
  { h: 30,  label: 'Orange' },
  { h: 45,  label: 'Amber' },
  { h: 60,  label: 'Yellow' },
  { h: 85,  label: 'Lime' },
  { h: 120, label: 'Green' },
  { h: 160, label: 'Mint' },
  { h: 185, label: 'Cyan' },
  { h: 200, label: 'Blue' },
  { h: 215, label: 'Sky' },
  { h: 250, label: 'Indigo' },
  { h: 280, label: 'Purple' },
  { h: 310, label: 'Magenta' },
  { h: 330, label: 'Pink' },
  { h: 350, label: 'Rose' },
]

// ─── Drawing Mode Toggle ───────────────────────────────────────────────────
// When drawingMode is true, the "point" gesture draws on screen.
// When false,  the "point" gesture picks colors from the palette.

function App() {
  const [handPos, setHandPos]       = useState({ x: 0.5, y: 0.5 })
  const [gesture, setGesture]       = useState('none')
  const [hue, setHue]               = useState(200)
  const [buildings, setBuildings]   = useState([])
  const [activeShape, setActiveShape] = useState('box')
  const [drawingMode, setDrawingMode] = useState(false)
  const [strokeCount, setStrokeCount] = useState(0)  // triggers re-render for count display

  // Refs —- avoid stale closures in socket callback
  const lastGestureRef    = useRef('none')
  const cooldownRef       = useRef(false)
  const modeCooldownRef   = useRef(false)   // prevents double-toggle on mode button
  const draggedShapeRef   = useRef(null)
  const hueRef            = useRef(hue)
  const activeShapeRef    = useRef(activeShape)
  const drawingModeRef    = useRef(drawingMode)

  // Canvas drawing refs
  const canvasRef         = useRef(null)
  const isDrawingRef      = useRef(false)
  const lastPointRef      = useRef(null)   // { x, y } in pixels
  const midPointRef       = useRef(null)   // for bezier control point

  useEffect(() => { hueRef.current = hue },             [hue])
  useEffect(() => { activeShapeRef.current = activeShape }, [activeShape])
  useEffect(() => { drawingModeRef.current = drawingMode }, [drawingMode])

  // ── Resize canvas to fill window ───────────────────────────────────────
  useEffect(() => {
    const resizeCanvas = () => {
      const canvas = canvasRef.current
      if (!canvas) return
      // Save current drawing, resize, and restore
      const tmp = canvas.toDataURL()
      canvas.width  = window.innerWidth
      canvas.height = window.innerHeight
      const ctx = canvas.getContext('2d')
      const img = new Image()
      img.onload = () => ctx.drawImage(img, 0, 0)
      img.src = tmp
    }
    window.addEventListener('resize', resizeCanvas)
    // Initialize
    if (canvasRef.current) {
      canvasRef.current.width  = window.innerWidth
      canvasRef.current.height = window.innerHeight
    }
    return () => window.removeEventListener('resize', resizeCanvas)
  }, [])

  // ── Core drawing function — smooth quadratic bezier ───────────────────
  const drawStroke = useCallback((px, py) => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')

    if (!isDrawingRef.current) {
      // Start a fresh stroke
      isDrawingRef.current = true
      lastPointRef.current = { x: px, y: py }
      midPointRef.current  = { x: px, y: py }

      ctx.beginPath()
      ctx.arc(px, py, 5, 0, Math.PI * 2)
      ctx.fillStyle = `hsl(${hueRef.current}, 90%, 65%)`
      ctx.fill()
      return
    }

    // Smooth midpoint for bezier control
    const mid = {
      x: (lastPointRef.current.x + px) / 2,
      y: (lastPointRef.current.y + py) / 2,
    }

    ctx.beginPath()
    ctx.moveTo(midPointRef.current.x, midPointRef.current.y)
    ctx.quadraticCurveTo(lastPointRef.current.x, lastPointRef.current.y, mid.x, mid.y)

    ctx.strokeStyle = `hsl(${hueRef.current}, 90%, 65%)`
    ctx.lineWidth   = 6
    ctx.lineCap     = 'round'
    ctx.lineJoin    = 'round'

    // Neon glow effect
    ctx.shadowBlur  = 18
    ctx.shadowColor = `hsl(${hueRef.current}, 100%, 70%)`

    ctx.stroke()

    lastPointRef.current = { x: px, y: py }
    midPointRef.current  = mid
  }, [])

  const stopDrawing = useCallback(() => {
    if (isDrawingRef.current) {
      isDrawingRef.current = false
      lastPointRef.current = null
      midPointRef.current  = null
      setStrokeCount(c => c + 1)
    }
  }, [])

  const clearCanvas = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    setStrokeCount(0)
  }, [])

  // ── Socket connection ──────────────────────────────────────────────────
  useEffect(() => {
    const newSocket = io('http://localhost:5001')

    newSocket.on('hand_data', (data) => {
      setHandPos({ x: data.x, y: data.y })
      setGesture(data.gesture)

      const px = data.x * window.innerWidth
      const py = data.y * window.innerHeight

      // Hide cursor element so it doesn't block elementsFromPoint
      const cursor = document.getElementById('hand-cursor')
      if (cursor) cursor.style.display = 'none'
      const elementsUnderHand = document.elementsFromPoint(px, py)
      if (cursor) cursor.style.display = 'flex'

      const overSwatch      = elementsUnderHand.some(el => el.classList?.contains('color-swatch'))
      const overShapeIcon   = elementsUnderHand.some(el => el.classList?.contains('shape-icon'))
      const overModeBtn     = elementsUnderHand.some(el => el.id === 'mode-toggle-btn' || el.closest?.('#mode-toggle-btn'))
      const overClearBtn    = elementsUnderHand.some(el => el.id === 'clear-canvas-btn' || el.closest?.('#clear-canvas-btn'))
      const overUI          = overSwatch || overShapeIcon || overModeBtn || overClearBtn

      // ── 0. Mode Toggle Button — pinch anywhere over it ─────────────
      if (data.gesture === 'pinch' && lastGestureRef.current !== 'pinch' && overModeBtn && !modeCooldownRef.current) {
        setDrawingMode(d => !d)
        stopDrawing()
        modeCooldownRef.current = true
        setTimeout(() => { modeCooldownRef.current = false }, 800)
      }

      // ── 0b. Clear Canvas Button — pinch anywhere over it ──────────
      if (data.gesture === 'pinch' && lastGestureRef.current !== 'pinch' && overClearBtn && !modeCooldownRef.current) {
        clearCanvas()
        modeCooldownRef.current = true
        setTimeout(() => { modeCooldownRef.current = false }, 800)
      }

      // ── 1. DRAW MODE — Point gesture draws on canvas ──────────────
      if (drawingModeRef.current) {
        if (data.gesture === 'point') {
          if (!overUI) {
            drawStroke(px, py)
          } else {
            // Over UI: stop current stroke but don't draw
            stopDrawing()
            // Color pick while hovering
            if (overSwatch) {
              const swatch = elementsUnderHand.find(el => el.classList?.contains('color-swatch'))
              const newHue = parseInt(swatch?.dataset?.hue)
              if (!isNaN(newHue)) setHue(newHue)
            }
          }
        } else {
          // Not pointing — end the stroke
          stopDrawing()
        }

        // Fist clears canvas in drawing mode
        if (data.gesture === 'fist' && lastGestureRef.current !== 'fist') {
          clearCanvas()
        }

        lastGestureRef.current = data.gesture
        return
      }

      // ── 2. BUILD MODE — Original gesture logic ────────────────────

      // Color selection via point
      if (data.gesture === 'point' && overSwatch) {
        const swatch = elementsUnderHand.find(el => el.classList?.contains('color-swatch'))
        const newHue = parseInt(swatch?.dataset?.hue)
        if (!isNaN(newHue)) setHue(newHue)
      }

      // Shape selection via pinch over shape panel
      if (data.gesture === 'pinch' && overShapeIcon) {
        const shapeBtn = elementsUnderHand.find(el => el.classList?.contains('shape-icon'))
        const shapeId  = shapeBtn?.dataset?.shape
        if (shapeId) {
          setActiveShape(shapeId)
          draggedShapeRef.current = shapeId
        }
      }

      // Drop shape on palm transition
      if (draggedShapeRef.current && lastGestureRef.current === 'pinch' && data.gesture === 'palm') {
        if (!overUI) {
          addBuilding(data.x, data.y, hueRef.current, draggedShapeRef.current)
        }
        draggedShapeRef.current = null
      }

      // Pinch in empty space creates building
      if (data.gesture === 'pinch' && lastGestureRef.current !== 'pinch' && !cooldownRef.current && !overUI) {
        addBuilding(data.x, data.y, hueRef.current, activeShapeRef.current)
        cooldownRef.current = true
        setTimeout(() => { cooldownRef.current = false }, 600)
      }

      // Fist deletes nearest building
      if (data.gesture === 'fist' && lastGestureRef.current !== 'fist') {
        removeClosestBuilding(data.x, data.y)
      }

      lastGestureRef.current = data.gesture
    })

    return () => newSocket.close()
  }, [drawStroke, stopDrawing, clearCanvas])

  const addBuilding = (x, y, h, type = 'box') => {
    setBuildings(prev => [...prev, {
      position: [x * 10 - 5, 0, y * 10 - 5],
      color:    `hsl(${h}, 80%, 60%)`,
      type,
      scale: 1
    }])
  }

  const removeClosestBuilding = (x, y) => {
    const hX = x * 10 - 5
    const hZ = y * 10 - 5
    setBuildings(prev => {
      if (!prev.length) return prev
      let minDist = Infinity, closestIdx = 0
      prev.forEach((b, i) => {
        const d = Math.hypot(b.position[0] - hX, b.position[2] - hZ)
        if (d < minDist) { minDist = d; closestIdx = i }
      })
      if (minDist < 1.5) {
        const next = [...prev]
        next.splice(closestIdx, 1)
        return next
      }
      return prev
    })
  }

  const gestureColor = `hsl(${hue}, 80%, 60%)`

  return (
    <div style={{ width: '100vw', height: '100vh', position: 'relative', overflow: 'hidden' }}>

      {/* ── 3D Canvas ── */}
      <Canvas shadows camera={{ position: [5, 5, 5], fov: 50 }}>
        <Experience buildings={buildings} handPos={handPos} gesture={gesture} hue={hue} />
      </Canvas>

      {/* ── Drawing Canvas Overlay ── */}
      <canvas
        ref={canvasRef}
        id="draw-canvas"
        style={{
          position: 'absolute', top: 0, left: 0,
          width: '100%', height: '100%',
          pointerEvents: 'none',
          zIndex: 5,
          opacity: drawingMode ? 1 : 0.4,
          transition: 'opacity 0.3s ease',
        }}
      />

      {/* ── Hand Cursor ── */}
      <div
        id="hand-cursor"
        className={`hand-cursor ${gesture === 'pinch' ? 'pinch' : ''} ${gesture === 'point' ? 'point' : ''}`}
        style={{
          left: `${handPos.x * 100}vw`,
          top:  `${handPos.y * 100}vh`,
          borderColor: gestureColor,
          boxShadow: `0 0 14px ${gestureColor}`,
        }}
      />

      {/* ── HUD ── */}
      <div className="hud">
        <h1>ASTR0BUILD v2.0</h1>
        <p style={{ opacity: 0.6, fontSize: '0.8rem', margin: '0' }}>Finger Gesture Sandbox</p>

        <div className="gesture-status">
          <div className="indicator active" style={{ color: gestureColor }} />
          <span style={{ fontWeight: 600, textTransform: 'uppercase', fontSize: '0.9rem' }}>
            {gesture === 'none' ? 'Searching Hand…' : gesture}
          </span>
        </div>

        <div style={{ marginTop: '20px', display: 'grid', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem' }}>
            <Palette size={16} /> Color: {hue}°
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem' }}>
            <Box size={16} /> Shape: {activeShape}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem' }}>
            <Hand size={16} /> Pos: {handPos.x.toFixed(2)}, {handPos.y.toFixed(2)}
          </div>
          {drawingMode && strokeCount > 0 && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem', color: gestureColor }}>
              <PenLine size={16} /> Strokes: {strokeCount}
            </div>
          )}
        </div>

        {/* Mode Toggle Button — activatable by pinch gesture */}
        <button
          id="mode-toggle-btn"
          className={`mode-toggle ${drawingMode ? 'drawing' : 'building'}`}
          onClick={() => {
            setDrawingMode(d => !d)
            stopDrawing()
          }}
          title={drawingMode ? 'Switch to Building Mode' : 'Switch to Drawing Mode'}
        >
          {drawingMode ? <><Eraser size={15} /> Building Mode</> : <><PenLine size={15} /> Draw Mode</>}
        </button>

        {drawingMode && (
          <button
            id="clear-canvas-btn"
            className="clear-btn"
            onClick={clearCanvas}
            title="Clear all drawings (or make a Fist gesture)"
          >
            <Eraser size={14} /> Clear Canvas
          </button>
        )}
      </div>

      {/* ── Controls Hint ── */}
      <div className="controls-hint">
        {drawingMode ? (
          <>
            <span><b>☝ Point</b> Draw on screen</span>
            <span style={{ opacity: 0.3 }}>|</span>
            <span><b>✊ Fist</b> Clear canvas</span>
            <span style={{ opacity: 0.3 }}>|</span>
            <span><b>Point → Color Panel</b> Pick ink color</span>
          </>
        ) : (
          <>
            <span><b>Pinch</b> Place Shape</span>
            <span style={{ opacity: 0.3 }}>|</span>
            <span><b>Point</b> Pick Color</span>
            <span style={{ opacity: 0.3 }}>|</span>
            <span><b>Fist</b> Delete</span>
            <span style={{ opacity: 0.3 }}>|</span>
            <span><b>Palm</b> Orbit Camera</span>
          </>
        )}
      </div>

      {/* ── Shape Drawer ── */}
      <div className="shape-drawer" style={{ opacity: drawingMode ? 0.35 : 1, transition: 'opacity 0.3s' }}>
        <div className="drawer-label">SHAPES</div>
        {SHAPES.map((shape) => {
          const Icon = shape.icon
          return (
            <div
              key={shape.id}
              data-shape={shape.id}
              className={`shape-icon ${activeShape === shape.id ? 'active' : ''}`}
              title={shape.label}
            >
              <Icon size={22} />
              <span className="shape-label">{shape.label}</span>
            </div>
          )
        })}
      </div>

      {/* ── Color Palette ── */}
      <div className="color-palette">
        <div className="palette-label">COLORS</div>
        {COLORS.map((c) => (
          <div
            key={c.h}
            data-hue={c.h}
            className={`color-swatch ${hue === c.h ? 'active' : ''}`}
            style={{ backgroundColor: `hsl(${c.h}, 80%, 60%)` }}
            title={`${c.label} (${c.h}°)`}
          />
        ))}
      </div>

    </div>
  )
}

export default App
