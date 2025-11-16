import React, { useEffect, useState, useRef } from "react"
import SeatMap from "./components/SeatMap"

export default function App() {
  const [states, setStates] = useState({})
  const [connected, setConnected] = useState(false)
  const wsRef = useRef(null)

  useEffect(() => {
    // Open a WebSocket to backend
    const ws = new WebSocket("ws://localhost:8000/ws/seat_states")
    wsRef.current = ws

    ws.onopen = () => {
      setConnected(true)
      console.log("WS connected")
    }
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data)
        if (msg.type === "seat_states") {
          setStates(msg.data || {})
        }
      } catch (e) {
        console.error("WS parse err", e)
      }
    }
    ws.onclose = () => {
      setConnected(false)
      console.log("WS closed")
    }
    ws.onerror = (e) => {
      console.error("WS err", e)
    }

    return () => {
      ws.close()
    }
  }, [])

  async function startInfer() {
    try {
      await fetch("http://localhost:8000/start_inference", { method: "POST" })
      alert("Inference started (backend). Wait a few seconds for updates.")
    } catch (e) {
      alert("Could not start inference. Is the backend running?");
      console.error(e)
    }
  }

  return (
    <div className="app">
      <div className="header">
        <div>
          <div className="title">Namma Seat Metro — Demo UI</div>
          <div className="small">WebSocket: {connected ? "connected" : "disconnected"}</div>
        </div>

        <div className="controls">
          <button className="btn" onClick={startInfer}>Start Inference</button>
          <a className="btn secondary" href="http://localhost:8000" target="_blank" rel="noreferrer">Backend</a>
        </div>
      </div>

      <div className="container">
        <div className="seat-map" aria-label="seat map area">
          <SeatMap states={states} />
        </div>

        <div className="legend">
          <h4>Legend</h4>
          <div className="legend-item"><div className="legend-dot" style={{background:"#16a34a"}}></div> Empty</div>
          <div className="legend-item"><div className="legend-dot" style={{background:"#e53e3e"}}></div> Occupied</div>
          <div className="legend-item"><div className="legend-dot" style={{background:"#9ca3af"}}></div> Unknown</div>

          <div className="status-box">
            <strong>Detected seats:</strong>
            <div style={{marginTop:8}}>{Object.keys(states).length || 0}</div>
            <div className="small">Seat states update automatically when backend runs.</div>
          </div>
        </div>
      </div>
    </div>
  )
}
