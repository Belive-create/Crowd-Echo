# CrowdEcho — Pedestrian Surveillance Video Dataset Guide

## 1. Why Fixed-Camera Video Footage Is Required
CrowdEcho does not simply count static heads in a single photo; it analyzes **movement dynamics, inter-zone flow vectors, velocity headings, and short-term predictive transitions**:
- **Why Image-Only Datasets Fail for Crowd Flow**: Datasets such as **UCF-QNRF**, **ShanghaiTech Part A/B**, and **NWPU-Crowd** provide high-density static images with dot annotations. While valuable for static head counting, they **lack temporal continuity ($\Delta t$)**, making it impossible to calculate ByteTrack persistent IDs, trajectory velocities, entry/exit gate crossings, or transition graphs ($T_{j \to i}$).
- **What CrowdEcho Requires**: Fixed-angle, overhead or oblique camera video footage at 15–30 FPS with continuous pedestrian movement across defined spatial boundaries.

---

## 2. Recommended Benchmark Video Datasets

| Dataset | Scene Type | Camera Setup | Resolution & FPS | Best Sequence for CrowdEcho |
| :--- | :--- | :--- | :--- | :--- |
| **MOTChallenge (MOT16 / MOT20)** | Public Plaza / Pedestrian Corridor | Fixed Overhead Camera | 1080p @ 30 FPS | `MOT16-03`, `MOT16-04`, `MOT20-01` |
| **Oxford Town Centre** | Active Urban Pedestrian Walkway | Fixed CCTV Oblique Angle | 1920x1080 @ 25 FPS | `TownCentreXVID.avi` / `.mp4` |
| **PETS 2009 Benchmark** | Campus Pedestrian Flow & Evacuation | Multi-Camera Fixed CCTV | 768x576 @ 25 FPS | `S2.L1 (Flow)`, `S2.L2 (Bottleneck)` |
| **Mall Dataset (ROCHV)** | Shopping Mall Concourse | Fixed Indoor Ceiling CCTV | 640x480 @ 25 FPS | `mall_dataset.mat` / frame sequence |

### 2.1 Download Instructions
- **MOTChallenge**: Visit [motchallenge.net](https://motchallenge.net/data/MOT16/) and download the MOT16 test/train zip. Extract `MOT16-04/img1` or convert the frame sequence to MP4 using:
  ```bash
  ffmpeg -framerate 30 -i %06d.jpg -c:v libx264 -pix_fmt yuv420p mot16_corridor.mp4
  ```
- **Oxford Town Centre**: Publicly hosted on academic mirrors (e.g. University of Oxford Active Vision Lab / Kaggle). Place the resulting `.mp4` into `data/oxford_town_centre.mp4`.

---

## 3. Built-In Offline Generator (No Download Required)
To ensure CrowdEcho runs out-of-the-box in zero-network environments:
- CrowdEcho includes an integrated OpenCV video synthesizer at [`backend/generate_sample_video.py`](file:///d:/Crowd%20echo/backend/generate_sample_video.py).
- Running `python backend/generate_sample_video.py` generates `data/sample_pedestrians.mp4` featuring walking human silhouettes, multi-zone pathways, and crossing velocities.
- To use your laptop's built-in webcam instead, pass `video_source=0` to `CVPipeline(video_source=0)`.
