"""Lightweight CPU-only YOLOv8n ONNX Person Detector + Persistent IoU/Velocity Tracker.
Runs without PyTorch or Ultralytics so cloud deployments (e.g., Render 512 MB Free Tier)
stay well within memory limits while using the exact pretrained YOLOv8n weights.
"""
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
import onnxruntime as ort


class _Track:
    """Single tracked pedestrian state for ByteTrack-style two-stage association."""

    def __init__(self, track_id: int, bbox: np.ndarray, conf: float):
        self.track_id = track_id
        self.bbox = bbox.astype(np.float32)  # [x1, y1, x2, y2]
        self.conf = conf
        self.vx = 0.0
        self.vy = 0.0
        self.missed = 0

    def predict(self) -> np.ndarray:
        """Predict next box using smoothed velocity."""
        pred = self.bbox.copy()
        pred[0] += self.vx
        pred[2] += self.vx
        pred[1] += self.vy
        pred[3] += self.vy
        return pred

    def update(self, new_bbox: np.ndarray, new_conf: float):
        old_cx = (self.bbox[0] + self.bbox[2]) * 0.5
        old_cy = (self.bbox[1] + self.bbox[3]) * 0.5
        new_cx = (new_bbox[0] + new_bbox[2]) * 0.5
        new_cy = (new_bbox[1] + new_bbox[3]) * 0.5
        self.vx = 0.6 * self.vx + 0.4 * float(new_cx - old_cx)
        self.vy = 0.6 * self.vy + 0.4 * float(new_cy - old_cy)
        self.bbox = new_bbox.astype(np.float32)
        self.conf = new_conf
        self.missed = 0


def _compute_iou_matrix(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float32)

    ax1, ay1, ax2, ay2 = boxes_a[:, 0:1], boxes_a[:, 1:2], boxes_a[:, 2:3], boxes_a[:, 3:4]
    bx1, by1, bx2, by2 = boxes_b[:, 0], boxes_b[:, 1], boxes_b[:, 2], boxes_b[:, 3]

    inter_x1 = np.maximum(ax1, bx1)
    inter_y1 = np.maximum(ay1, by1)
    inter_x2 = np.minimum(ax2, bx2)
    inter_y2 = np.minimum(ay2, by2)

    inter_w = np.maximum(0.0, inter_x2 - inter_x1)
    inter_h = np.maximum(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h

    area_a = np.maximum(0.0, (ax2 - ax1) * (ay2 - ay1))
    area_b = np.maximum(0.0, (bx2 - bx1) * (by2 - by1))
    union = area_a + area_b - inter_area + 1e-6
    return inter_area / union


class OnnxYoloTracker:
    """Pretrained YOLOv8n ONNX person detector + ByteTrack-style persistent tracker."""

    def __init__(
        self,
        onnx_path: str,
        conf_thresh: float = 0.35,
        low_conf_thresh: float = 0.15,
        iou_nms_thresh: float = 0.45,
        track_iou_thresh: float = 0.25,
        max_missed: int = 15,
    ):
        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = 2
        sess_opts.inter_op_num_threads = 1
        sess_opts.enable_mem_pattern = True
        sess_opts.enable_cpu_mem_arena = True

        self.session = ort.InferenceSession(
            onnx_path,
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name
        self.conf_thresh = conf_thresh
        self.low_conf_thresh = low_conf_thresh
        self.iou_nms_thresh = iou_nms_thresh
        self.track_iou_thresh = track_iou_thresh
        self.max_missed = max_missed
        self.tracks: List[_Track] = []
        self.next_track_id = 1

    def reset_tracker(self):
        self.tracks = []
        self.next_track_id = 1

    def _preprocess(self, frame: np.ndarray) -> Tuple[np.ndarray, float, int, int]:
        """Letterboxes BGR image to 640x640 RGB float32 NCHW."""
        h, w = frame.shape[:2]
        scale = min(640.0 / w, 640.0 / h)
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR)

        canvas = np.full((640, 640, 3), 114, dtype=np.uint8)
        pad_x = (640 - nw) // 2
        pad_y = (640 - nh) // 2
        canvas[pad_y : pad_y + nh, pad_x : pad_x + nw] = resized

        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        blob = rgb.astype(np.float32) / 255.0
        blob = np.transpose(blob, (2, 0, 1))[np.newaxis, ...]
        return np.ascontiguousarray(blob), scale, pad_x, pad_y

    def _detect_persons(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Returns (boxes_xyxy, confs) for COCO class 0 (person) above low_conf_thresh."""
        h, w = frame.shape[:2]
        blob, scale, pad_x, pad_y = self._preprocess(frame)
        outputs = self.session.run(None, {self.input_name: blob})
        preds = outputs[0][0].T  # shape: (8400, 84)

        # Class 0 = person (index 4 in YOLOv8 output)
        person_scores = preds[:, 4]
        mask = person_scores >= self.low_conf_thresh
        if not np.any(mask):
            return np.empty((0, 4), dtype=np.float32), np.empty((0,), dtype=np.float32)

        filtered = preds[mask]
        scores = person_scores[mask]

        cx = filtered[:, 0] - pad_x
        cy = filtered[:, 1] - pad_y
        bw = filtered[:, 2]
        bh = filtered[:, 3]

        x1 = np.clip((cx - bw * 0.5) / scale, 0, w)
        y1 = np.clip((cy - bh * 0.5) / scale, 0, h)
        x2 = np.clip((cx + bw * 0.5) / scale, 0, w)
        y2 = np.clip((cy + bh * 0.5) / scale, 0, h)

        xywh = np.stack([x1, y1, x2 - x1, y2 - y1], axis=1).tolist()
        indices = cv2.dnn.NMSBoxes(
            xywh,
            scores.tolist(),
            score_threshold=self.low_conf_thresh,
            nms_threshold=self.iou_nms_thresh,
        )
        if len(indices) == 0:
            return np.empty((0, 4), dtype=np.float32), np.empty((0,), dtype=np.float32)

        idx = np.array(indices).flatten()
        boxes_xyxy = np.stack([x1[idx], y1[idx], x2[idx], y2[idx]], axis=1).astype(np.float32)
        confs = scores[idx].astype(np.float32)
        return boxes_xyxy, confs

    def _greedy_match(
        self,
        track_indices: List[int],
        det_boxes: np.ndarray,
        det_confs: np.ndarray,
        matched_tracks: set,
        matched_dets: set,
    ):
        if not track_indices or len(det_boxes) == 0:
            return
        pred_boxes = np.stack([self.tracks[i].predict() for i in track_indices], axis=0)
        iou_mat = _compute_iou_matrix(pred_boxes, det_boxes)

        pairs = []
        for r, ti in enumerate(track_indices):
            for c in range(len(det_boxes)):
                if iou_mat[r, c] >= self.track_iou_thresh:
                    pairs.append((float(iou_mat[r, c]), ti, c))
        pairs.sort(reverse=True, key=lambda x: x[0])

        for _, ti, di in pairs:
            if ti in matched_tracks or di in matched_dets:
                continue
            self.tracks[ti].update(det_boxes[di], float(det_confs[di]))
            matched_tracks.add(ti)
            matched_dets.add(di)

    def track(self, frame: np.ndarray) -> List[Tuple[np.ndarray, int, float]]:
        """Runs person detection + ByteTrack-style two-stage association.
        Returns list of (bbox_xyxy, track_id, confidence).
        """
        boxes, confs = self._detect_persons(frame)
        high_mask = confs >= self.conf_thresh
        low_mask = (confs >= self.low_conf_thresh) & (~high_mask)

        high_boxes, high_confs = boxes[high_mask], confs[high_mask]
        low_boxes, low_confs = boxes[low_mask], confs[low_mask]

        matched_tracks = set()
        matched_high = set()

        all_track_idx = list(range(len(self.tracks)))
        # Stage 1: match existing tracks to high-confidence detections
        self._greedy_match(all_track_idx, high_boxes, high_confs, matched_tracks, matched_high)

        # Stage 2: ByteTrack recovery — match remaining tracks to low-confidence detections
        remaining_tracks = [i for i in all_track_idx if i not in matched_tracks]
        matched_low = set()
        self._greedy_match(remaining_tracks, low_boxes, low_confs, matched_tracks, matched_low)

        # Increment missed count on unmatched tracks
        surviving: List[_Track] = []
        for i, tr in enumerate(self.tracks):
            if i not in matched_tracks:
                tr.missed += 1
            if tr.missed <= self.max_missed:
                surviving.append(tr)
        self.tracks = surviving

        # Spawn new tracks only from unmatched high-confidence detections
        for di in range(len(high_boxes)):
            if di not in matched_high:
                self.tracks.append(_Track(self.next_track_id, high_boxes[di], float(high_confs[di])))
                self.next_track_id += 1

        # Output active tracks (detected in current frame)
        active_outputs: List[Tuple[np.ndarray, int, float]] = []
        for tr in self.tracks:
            if tr.missed == 0:
                active_outputs.append((tr.bbox.copy(), tr.track_id, tr.conf))
        return active_outputs
