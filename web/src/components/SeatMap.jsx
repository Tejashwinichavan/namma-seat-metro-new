import React from "react"

/**
 * Very small seat map renderer.
 * Expects props.states = { "s01": "occupied", "s02": "empty", ... }
 *
 * Coordinates are hard-coded demo positions — replace with real seat polygons from your JSON later.
 */

const demoSeats = [
  { id: "s01", x: 24, y: 24 },
  { id: "s02", x: 128, y: 24 },
  { id: "s03", x: 232, y: 24 },
  { id: "s04", x: 336, y: 24 },
  { id: "s05", x: 24, y: 100 },
  { id: "s06", x: 128, y: 100 },
  { id: "s07", x: 232, y: 100 },
  { id: "s08", x: 336, y: 100 }
]

export default function SeatMap({ states }) {
  return (
    <>
      {demoSeats.map((s) => {
        const st = states[s.id] || "unknown"
        const bg = st === "occupied" ? "#e53e3e" : st === "empty" ? "#16a34a" : "#9ca3af"
        return (
          <div
            key={s.id}
            className="seat"
            style={{
              left: s.x,
              top: s.y,
              background: bg
            }}
            title={`${s.id} — ${st}`}
          >
            {s.id}
          </div>
        )
      })}
    </>
  )
}
