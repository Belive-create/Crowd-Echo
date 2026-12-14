# Deploying CrowdEcho on Render (Free Tier Ready)

CrowdEcho is configured to deploy as a single Docker Web Service on **Render** (`render.yaml` + `Dockerfile`), optimized to run within **Render's Free Tier (512 MB RAM)** using **ONNX Runtime + `yolov8n.onnx` + headless OpenCV** (zero PyTorch runtime overhead).

One service builds and serves both the React frontend and the FastAPI + WebSocket + YOLOv8n backend on the same public HTTPS URL.

---

## Step 1: Upload Project to GitHub
If `git` is installed, push `d:\Crowd echo` directly:
```bash
git init
git add .
git commit -m "CrowdEcho Render Free Tier ready"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
Or if using **GitHub.com Browser Drag-and-Drop**: upload the clean export folder `D:\CrowdEcho-GitHub` (which contains only the ~63 project files without `venv`, `node_modules`, `.cache`, or `*.pt`, while keeping `backend/yolov8n.onnx` at 12.2 MB).

---

## Step 2: Deploy on Render
1. Log in to **[dashboard.render.com](https://dashboard.render.com)**.
2. Click **New +** → **Blueprint** (or **New +** → **Web Service** → **Docker**).
3. Connect your GitHub repository.
4. Render automatically reads [`render.yaml`](file:///d:/Crowd%20echo/render.yaml) (`plan: free`) and [`Dockerfile`](file:///d:/Crowd%20echo/Dockerfile).
5. Click **Apply / Deploy** (build takes ~2 minutes).

---

## Step 3: Use Your Public Link
Once deployed, open your Render URL (e.g. `https://crowdecho.onrender.com`):
- **Simulation Mode**: Instant 4-scenario fest demos + Time Scrubber (`Now`, `+1m`, `+3m`, `+5m`).
- **Test Video (Top Header)**: Upload any `.mp4 / .avi / .mov / .webm` crowd recording (up to 100 MB), click **Run Accuracy Test** or **Stream Live on Console**, and view crowd counts, predicted congestion, and accuracy graphs.

*(Note: On Render's Free Tier, the container sleeps after 15 minutes of inactivity and resets ephemeral uploads/SQLite on restart.)*
