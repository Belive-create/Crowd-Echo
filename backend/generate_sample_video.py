"""Generates a high-quality synthetic pedestrian surveillance video for CrowdEcho demo.
Creates walking pedestrians moving between campus zones with realistic silhouettes.
"""
import cv2
import numpy as np
import random
import os

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_VIDEO = os.path.join(_BASE_DIR, "data", "sample_pedestrians.mp4")

def create_pedestrian_sample_video(output_path=_DEFAULT_VIDEO, duration_sec=15, fps=25):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    total_frames = duration_sec * fps
    
    # Initialize pedestrians
    num_peds = 22
    pedestrians = []
    
    colors = [
        (40, 60, 180),   # Maroon
        (180, 80, 40),   # Blue
        (40, 160, 60),   # Green
        (180, 160, 40),  # Cyan
        (60, 60, 60),    # Charcoal
        (140, 40, 140)   # Purple
    ]

    for i in range(num_peds):
        pedestrians.append({
            "id": i + 1,
            "x": float(random.randint(50, 590)),
            "y": float(random.randint(80, 400)),
            "speed_x": random.uniform(-1.8, 2.2),
            "speed_y": random.uniform(-0.8, 0.8),
            "size": random.randint(22, 34),
            "color": random.choice(colors),
            "stride": random.uniform(0, 6.28)
        })

    for f in range(total_frames):
        # Background: Campus corridor floor with perspective lines
        frame = np.full((height, width, 3), (22, 25, 30), dtype=np.uint8)
        
        # Grid tiles
        for y in range(60, height, 40):
            cv2.line(frame, (0, y), (width, y), (32, 36, 44), 1)
        for x in range(0, width, 60):
            cv2.line(frame, (x, 60), (x, height), (32, 36, 44), 1)
            
        # Corridor dividing lanes
        cv2.line(frame, (280, 40), (280, 440), (45, 55, 75), 2)
        cv2.line(frame, (320, 220), (610, 220), (45, 55, 75), 2)
        
        # Zone boundary overlays (subtle)
        cv2.putText(frame, "ZONE A (MAIN STAGE)", (50, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (60, 80, 120), 1)
        cv2.putText(frame, "ZONE B (FOOD COURT)", (340, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (60, 80, 120), 1)
        cv2.putText(frame, "ZONE D (EXHIBITION)", (340, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (60, 80, 120), 1)

        # Draw and update pedestrians
        # Sort by y-coordinate for realistic depth occlusion
        pedestrians.sort(key=lambda p: p["y"])

        for p in pedestrians:
            p["x"] += p["speed_x"]
            p["y"] += p["speed_y"]
            p["stride"] += 0.25

            # Boundary bounce/wrap
            if p["x"] < 40 or p["x"] > 600:
                p["speed_x"] *= -1
            if p["y"] < 80 or p["y"] > 430:
                p["speed_y"] *= -1

            cx = int(p["x"])
            cy = int(p["y"])
            s = p["size"]
            c = p["color"]

            # Draw human silhouette
            # Head
            cv2.circle(frame, (cx, cy - int(s * 1.3)), int(s * 0.32), (210, 190, 180), -1)
            # Torso
            cv2.ellipse(frame, (cx, cy - int(s * 0.6)), (int(s * 0.45), int(s * 0.7)), 0, 0, 360, c, -1)
            # Walking leg stride
            offset = int(np.sin(p["stride"]) * (s * 0.3))
            cv2.line(frame, (cx - int(s * 0.2), cy), (cx - int(s * 0.3) + offset, cy + int(s * 0.6)), (40, 40, 40), 3)
            cv2.line(frame, (cx + int(s * 0.2), cy), (cx + int(s * 0.3) - offset, cy + int(s * 0.6)), (40, 40, 40), 3)
            # Shoulders / Arms
            cv2.line(frame, (cx - int(s * 0.4), cy - int(s * 0.7)), (cx - int(s * 0.3) - offset, cy - int(s * 0.2)), c, 2)
            cv2.line(frame, (cx + int(s * 0.4), cy - int(s * 0.7)), (cx + int(s * 0.3) + offset, cy - int(s * 0.2)), c, 2)

        out.write(frame)

    out.release()
    print(f"Sample pedestrian video successfully generated: {output_path} ({total_frames} frames)")

if __name__ == "__main__":
    create_pedestrian_sample_video()
