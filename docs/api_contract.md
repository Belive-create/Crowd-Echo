# CrowdEcho API Contract & Protocol Specification

## 1. Overview
CrowdEcho provides a real-time event operations interface delivering crowd telemetry, predictive flow modeling, risk categorisation, and dispatch recommendations. 
All communications conform to this contract, enabling decoupled frontend and backend development.

---

## 2. Communication Channels

### 2.1 WebSocket Stream: `/ws/live`
- **Direction**: Server -> Client (bidirectional for mode changes)
- **Frequency**: Emitted every 1.0s (or upon analysis tick)
- **Payload**: Full `CrowdEchoLiveState` (see [`schema.json`](file:///d:/Crowd%20echo/docs/schema.json))
- **Client Commands**:
  - `{"action": "SET_MODE", "mode": "LIVE" | "SIMULATION"}`
  - `{"action": "SET_SCENARIO", "scenario": "CONCERT_RUSH" | "FOOD_SURGE" | "EXIT_STAMPEDE" | "NORMAL_FLOW"}`
  - `{"action": "ACK_ALERT", "alert_id": "ALT-1092"}`

### 2.2 REST Endpoints

| Method | Endpoint | Description | Request Body | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Healthcheck & system status | None | `{"status": "ok", "mode": "SIMULATION", "fps": 24.2}` |
| `GET` | `/api/state` | Latest snapshot of state | None | `CrowdEchoLiveState` |
| `POST` | `/api/mode` | Switch between Live & Sim | `{"mode": "LIVE" \| "SIMULATION"}` | `{"status": "success", "mode": ...}` |
| `GET` | `/api/scenarios` | List available simulation scenarios | None | `[{"id": "...", "name": "...", "description": "..."}]` |
| `POST` | `/api/scenarios/select` | Activate scripted scenario | `{"scenario_id": "CONCERT_RUSH"}` | `{"status": "active", ...}` |
| `GET` | `/api/zones` | Zone configurations & capacities | None | `[{"zone_id": "zone_a", "capacity": 250, ...}]` |
| `POST` | `/api/zones/{id}/capacity` | Update zone capacity limit | `{"capacity": 300}` | `{"zone_id": "zone_a", "capacity": 300}` |
| `GET` | `/api/history` | Historical timeline for analytics | `?minutes=60` | `{"series": [{"timestamp": "...", "counts": {...}}]}` |
| `GET` | `/api/stream/{zone_id}` | MJPEG stream of annotated camera feed | None | `multipart/x-mixed-replace` |

---

## 3. Core Models & Mathematical Formulation

### 3.1 Prediction Formula
For horizon $h \in \{1, 3, 5\}$ minutes:
$$P(t + h) = C(t) + h \cdot (\alpha \cdot I(t) - \beta \cdot O(t)) + \gamma \cdot \sum_{j \neq i} T_{j \to i}(t)$$
- $C(t)$: Current zone occupancy
- $I(t)$: Incoming rate (people/min), smoothed via moving average + exponential decay ($\alpha_{EMA} = 0.3$)
- $O(t)$: Outgoing rate (people/min), similarly smoothed
- $\alpha, \beta$: Empirical calibration factors (default: $\alpha = 0.95, \beta = 0.90$)
- $T_{j \to i}(t)$: Propagated inflow from connected adjacent zones in the zone-transition graph
- $\gamma$: Transition coupling coefficient (default: $0.85$)

### 3.2 Risk Classification
$$\text{Density Ratio } D(t) = \frac{\text{Occupancy}(t)}{\text{Configured Capacity}}$$
- **NORMAL**: $D(t) < 0.70$ (Calm indicator)
- **WARNING**: $0.70 \le D(t) < 0.90$ (Active monitoring required)
- **CRITICAL**: $D(t) \ge 0.90$ (Congestion breach imminent or occurring; trigger dispatch/diversion)

### 3.3 Rule-Based Action Rules
- **Rule 1 (Bottleneck Inflow)**: If $P(t+3) > 1.0 \times \text{Capacity}$ and $I(t) > 1.5 \times O(t)$:
  Action: `REDIRECT` incoming corridor flow to lowest-density adjacent zone; dispatch 2 volunteers.
- **Rule 2 (Sudden Outflow Surge)**: If adjacent zone $j$ has $O_j(t) > 20$ directed toward zone $i$:
  Action: Pre-emptively hold entry at upstream barriers and clear exit lanes.
- **Rule 3 (Exit Impasse)**: If Exit Gate $D(t) > 0.85$:
  Action: Open overflow egress gates 3 and 4 immediately.
