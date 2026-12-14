# CrowdEcho: Predictive Crowd-Congestion System

> **A real-time, predictive crowd intelligence and tactical dispatch console for event organizers.**  
> Built for hackathons, campus festivals, and arena operations. Designed as a high-density, professional command-center operations console (airport dispatch aesthetic) running **100% locally on a single laptop CPU**.

---

## 1. What CrowdEcho Does
CrowdEcho continuously answers three operational questions for event safety teams:
1. **What is happening in the venue right now?**  
   Real-time multi-zone headcounts, spatial density percentages, ByteTrack persistent IDs, and inflow/outflow velocities.
2. **Where will the crowd move in the next few minutes?**  
   Inter-zone transition vectors, flow propagation, and $+1$, $+3$, and $+5$ minute predictive occupancy forecasting.
3. **What should the organiser do to prevent congestion?**  
   Automated rule-based operational directives (e.g. queue diversions, barrier repositioning, volunteer marshal dispatch).

---

## 2. Demo Scenario: Technova Campus Fest
Monitors 5 interconnected campus zones:
- **Zone A: Main Stage** (Capacity: 250) — Primary performance arena
- **Zone B: Food Court** (Capacity: 200) — High turnover refreshment zone
- **Zone C: Registration** (Capacity: 120) — Entryway check-in counters
- **Zone D: Exhibition Hall** (Capacity: 180) — Interactive project display stalls
- **Zone E: Exit Gate** (Capacity: 100) — Primary egress thoroughfare

---

## 3. Architecture (6 Core Modules)

```
+----------------------------------------------------------------------------------------------------+
|                                    1. INPUT & SIMULATION LAYER                                     |
|           Local Webcams (0)  |  Fixed Surveillance MP4s  |  Scripted Scenario Simulator            |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                               2. COMPUTER VISION & TRACKING PIPELINE                               |
|        Ultralytics YOLOv8n (CPU Frame-Skipping)  +  ByteTrack Persistent ID & Velocity Heading     |
|                       Polygon Zone Assignment via Ray-Casting (pointPolygonTest)                   |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                                3. MOVEMENT & PREDICTION ENGINE                                     |
|    Inflow / Outflow EMA Smoothing (α = 0.3)  +  Inter-Zone Transition Graph Flow Propagation       |
|            Forecasting Formula: P(t+h) = C(t) + h*(α*I - β*O) + γ*Σ T_j->i for h in {1, 3, 5}      |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                         4. RISK ASSESSMENT & RULE-BASED RECOMMENDATIONS                            |
|             Risk Classification: Normal (<70%)  |  Warning (70-89%)  |  Critical (≥90%)            |
|       Rule-based Dispatch Directives: REDIRECT / DEPLOY / RESTRICT / MONITOR with time-to-event    |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                                    5. DATA PERSISTENCE & API                                       |
|             SQLite History (crowdecho.db)  |  FastAPI WebSocket (/ws/live)  |  MJPEG Stream        |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                                  6. REACT OPERATIONS CONSOLE                                       |
|     Hero Vector SVG Venue Map  |  Time Scrubber (Now, +1m, +3m, +5m)  |  Live YOLO Stream HUD      |
|                 Forecast Matrix  |  Tactical Dispatch Queue  |  Recharts Forensics                 |
+----------------------------------------------------------------------------------------------------+
```

---

## 4. Hardware Profile & Performance
- **Target Machine**: HP Victus Laptop (Intel Core i7, 16GB RAM).
- **GPU Requirement**: **None**. Runs on CPU using:
  - `yolov8n` (smallest 6.2 MB pretrained YOLO model).
  - Frame-skipping ($k=2$) with track interpolation.
  - Efficient OpenCV matrix operations.
- **Sustained Throughput**: **24+ FPS** on standard CPU.

---

## 5. Quick Start (One-Command Launch)

### Prerequisites
- Python 3.11 – 3.14
- Node.js v18+ and npm

### Step 1: Start Backend
Double-click `start_backend.bat` or run:
```bat
cd /d "d:\Crowd echo\backend"
venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
*Backend runs on `http://127.0.0.1:8000` with WebSocket at `ws://127.0.0.1:8000/ws/live`.*

### Step 2: Start Frontend
Double-click `start_frontend.bat` or run:
```bat
cd /d "d:\Crowd echo\frontend"
npm run dev
```
*Open your browser at `http://127.0.0.1:5173` to access the Event Operations Console.*

---

## 6. Mathematical Formulation

### 6.1 Prediction Formula
For horizon $h \in \{1, 3, 5\}$ minutes:
$$P(t + h) = C(t) + h \cdot (\alpha \cdot I(t) - \beta \cdot O(t)) + \gamma \cdot \sum_{j \neq i} T_{j \to i}(t)$$
- $C(t)$: Current zone headcount
- $I(t), O(t)$: Inflow / Outflow rates (people/min), smoothed via Exponential Moving Average ($\alpha_{EMA} = 0.30$)
- $\alpha, \beta$: Empirical inflow/outflow calibration weights (defaults: $\alpha = 0.95, \beta = 0.90$)
- $T_{j \to i}(t)$: Propagated crowd transition rate from connected adjacent zones
- $\gamma$: Transition coupling coefficient ($\gamma = 0.85$)

### 6.2 Risk Thresholds
$$\text{Density Ratio } D(t) = \frac{\text{Occupancy}(t)}{\text{Configured Capacity}}$$
- **NORMAL**: $D(t) < 0.70$
- **WARNING**: $0.70 \le D(t) < 0.90$
- **CRITICAL**: $D(t) \ge 0.90$ (Triggers pulsing red indicator and urgent dispatch directive)

---

## 7. Scripted Scenarios (Demo Simulation Mode)
The console includes a clearly labeled **Live / Simulation** toggle. In Simulation mode, you can select from 4 repeatable scenarios:
1. **Evening Concert Surge (`CONCERT_RUSH`)**: Heavy migration from Food Court into Main Stage; triggers $+3$ min critical overflow (268/250 people).
2. **Dinner Break Surge (`FOOD_SURGE`)**: Sudden rush to Food Court; queue exceeds threshold, triggering auxiliary counter directives.
3. **Event Finale Egress (`EGRESS_STAMPEDE`)**: Mass exodus toward Exit Gate; triggers emergency egress gate opening.
4. **Steady Afternoon Flow (`NORMAL_FLOW`)**: Balanced, safe attendance across all zones.

---

## 8. Running the Automated Test Suite
To verify all prediction formulas, CV tracking, ray-casting, and database operations:
```bat
d:\Crowd echo\backend\venv\Scripts\pytest.exe "d:\Crowd echo\backend"
```
*Runs 15 comprehensive unit tests.*

---

## 9. Project Directory Structure
```
d:\Crowd echo\
├── backend\
│   ├── cv_pipeline.py          # YOLOv8n + ByteTrack + ray-casting
│   ├── prediction.py           # EMA smoothing & horizon forecast equations
│   ├── recommendations.py      # Rule-based dispatch action engine
│   ├── simulator.py            # Scripted crowd dynamic scenarios
│   ├── models.py               # Pydantic schemas (docs/schema.json)
│   ├── config.py               # Zone definitions & calibration parameters
│   ├── database.py             # SQLite persistence & analytics
│   ├── main.py                 # FastAPI server, WebSockets & MJPEG stream
│   ├── zones_config.json       # 2D zone polygon coordinates
│   ├── yolov8n.pt              # Smallest pretrained YOLO weights (6.2 MB)
│   └── test_*.py               # Automated pytest suite (15 tests)
├── frontend\
│   ├── src\
│   │   ├── components\
│   │   │   ├── Header.jsx           # Status ticker, clock, scenario selector
│   │   │   ├── MetricsOverview.jsx  # High-density summary cards
│   │   │   ├── VenueMap.jsx         # Hero SVG floor plan + flow arrows + scrubber
│   │   │   ├── CameraPanel.jsx      # YOLO bounding box HUD & MJPEG video stream
│   │   │   ├── PredictionMatrix.jsx # Horizon table (+1m, +3m, +5m)
│   │   │   ├── AlertsQueue.jsx      # Tactical dispatch directives
│   │   │   └── AnalyticsModal.jsx   # Recharts historical curves & forensics
│   │   ├── hooks\useLiveCrowd.js    # WebSocket client & reconnect logic
│   │   ├── App.jsx                  # Asymmetric operations console grid
│   │   └── index.css                # Tailwind design tokens & flow animations
│   ├── package.json
│   └── vite.config.js
├── data\
│   ├── sample_pedestrians.mp4   # Looping test surveillance video
│   └── crowdecho.db             # SQLite history database
├── docs\
│   ├── api_contract.md          # REST & WebSocket protocol specs
│   ├── schema.json              # Formal JSON schema for live state
│   ├── design_brief.md          # Color tokens, typography & layout rules
│   ├── judge_demo_script.md     # 3-minute hackathon presentation script
│   └── sample_videos_guide.md   # Pedestrian video benchmark guide
├── start_backend.bat            # One-command backend startup
├── start_frontend.bat           # One-command frontend startup
└── README.md
```

---

## 10. License & Hackathon Attribution
Developed for the hackathon event crowd management challenge. Uses open-source tools: Ultralytics YOLOv8, ByteTrack, FastAPI, React, and Tailwind CSS.
