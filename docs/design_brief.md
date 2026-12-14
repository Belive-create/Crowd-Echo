# CrowdEcho — Design Brief & Visual Identity System

## 1. Design Direction: Event Operations Console
CrowdEcho's interface is engineered as an **industrial event command center** (akin to airport flight control or municipal transit dispatch). It prioritizes rapid visual scanning under high-stress conditions (e.g. projecting onto a 1080p screen at a college fest control booth or stadium security desk).

---

## 2. Color System & Tokens

### 2.1 Surfaces & Geometry (Warm Obsidian)
- `Canvas (App BG)`: `#0d0f12` (Warm charcoal obsidian, never pure `#000000` or corporate navy)
- `Panel Base`: `#13161c` (Solid structural panel background)
- `Subpanel / Inset`: `#181c24` (Data cells, table rows, feed frames)
- `Hover / Active`: `#212632` (Selected interactive state)
- `Border Primary`: `#2b3140` (1px crisp structural perimeter)
- `Border Subtle`: `#1a1e27` (Internal dividing hairbars)

### 2.2 Functional Accents
- `Signature Console Accent`: `#e2b342` (Technical Industrial Gold / Tungsten — for scrubbers, tabs, active indicators)
- `Accent Muted`: `#94762c`

### 2.3 Strict Traffic-Light Semantics (Reserved ONLY for Risk)
Traffic-light colors are never used for branding, links, or decoration. They exclusively signal crowd density risk:
- **NORMAL**: `#10b981` (Muted emerald) | BG: `#064e3b33` | Border: `#05966955`
- **WARNING**: `#f59e0b` (Alert amber) | BG: `#78350f33` | Border: `#d9770655`
- **CRITICAL**: `#ef4444` (Vibrant crimson) | BG: `#7f1d1d44` | Border: `#dc262688`

### 2.4 Typography Hierarchy
- `Text Primary`: `#f1f3f7` (High-contrast technical white)
- `Text Secondary`: `#8f98a8` (Metadata, unit labels, timestamps)
- `Text Muted`: `#576070` (Grid indices, hardware specs)

---

## 3. Typography Stack (100% Locally Loaded)
- **Display & Section Headers**: `Space Grotesk` / `Barlow Condensed` (Uppercase, track 0.05em, authoritative, compact)
- **Counters & Numerical Data**: `JetBrains Mono` / `IBM Plex Mono` with `font-variant-numeric: tabular-nums` (prevents jitter when numbers tick up and down)
- **Body & Operational Copy**: `Plus Jakarta Sans` / System UI Sans

---

## 4. Spacing, Grid & Density Scale
- **Grid Layout**: Asymmetric 12-column layout designed for 1080p viewport without vertical page scrolling during critical live ops.
- **Spacing Units**:
  - Micro: `2px` / `4px`
  - Compact: `8px` / `12px`
  - Standard: `16px`
- **Corner Radii**: Sharp technical radius `4px` (panels) and `2px` (badges). No bubbly round cards.
- **Borders**: Continuous 1px solid hairline borders with subtle corner registration marks (`+` ticks).

---

## 5. Layout Architecture (1080p Command Center)

```
+----------------------------------------------------------------------------------------------------+
| [CROWDECHO OPS]  Fest: Technova '26 | Active: 5 Zones | Mode: [● LIVE / SIMULATION] | UTC+5:30 02:40 |
+----------------------------------------------------------------------------------------------------+
| [ TOTAL OCCUPANCY: 612 / 850 ]  [ MAX SURGE: Main Stage (87%) ]  [ NET INFLOW: +24/m ] [ CRITICAL: 1 ] |
+------------------------------------------------------------------+---------------------------------+
| VENUE DIGITAL TWIN (THE HERO ELEMENT)                            | LIVE CV TRACKING FEED           |
| Custom SVG Map of 5 Fest Zones:                                  | Camera: CAM-01 [Main Stage]     |
| - Polygons shaded by Risk state (Normal / Warning / Critical)    | - Real-time YOLO Bounding Boxes |
| - Dynamic directional flow arrows (inter-zone particle trail)     | - ByteTrack ID & Vector HUD     |
| - Interactive Horizon Scrubber: [ NOW | +1 MIN | +3 MIN | +5 MIN] | - Inflow / Outflow Gate Overlay |
+------------------------------------------------------------------+---------------------------------+
| PREDICTION & FLOW MATRIX                                         | DISPATCH & ACTION QUEUE         |
| Table: Zone | Cap | Live | +1m | +3m | +5m | Net Flow | Risk       | Scannable Operational Actions:  |
| - Inline sparkline / bar                                         | [CRIT] Main Stage: 268/250 in 3m|
| - Delta indicator                                                | -> Redirect Gate 2 to Exh. Lawns|
+------------------------------------------------------------------+---------------------------------+
```

---

## 6. Motion & Interaction Rules
1. **Pulsing**: Only active on zones or alerts in `CRITICAL` state (subtle 1.5s ease-in-out breathing effect on border).
2. **Flow Arrows**: Directional dash-offset animation moving along zone pathways proportional to transfer rate.
3. **Number Ticks**: Rapid smooth tabular digit flip, zero layout reflow.
4. **Time Scrubber**: Instantaneous matrix & map state recalculation between $t_0, t_{+1}, t_{+3}, t_{+5}$.
