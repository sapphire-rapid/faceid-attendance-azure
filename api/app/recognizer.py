"""The face pipeline: find faces -> straighten + crop -> turn into numbers -> compare.

These are exactly the steps notebook 01 measured. The threshold in config.json
is only valid if this file does the same thing the notebook did.
"""
import json
from pathlib import Path

import numpy as np
from deepface import DeepFace


def unit(v):
    """Scale vectors to length 1, so a dot product = cosine similarity."""
    v = np.asarray(v, dtype=np.float32)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Recognizer:
    def __init__(self, artifacts_dir: str):
        cfg = json.loads((Path(artifacts_dir) / "config.json").read_text())
        g = np.load(Path(artifacts_dir) / "gallery.npz")
        self.model = cfg["model_name"]            # e.g. "Facenet512"
        self.detector = cfg["detector_backend"]   # e.g. "yolov11n"
        self.threshold = float(cfg["match_threshold"])
        self.min_face = int(cfg["min_face_px"])
        self.mean = g["mean"] if cfg.get("mean_centering") else None

    def warmup(self):
        """Load both models once (downloads weights on first run)."""
        DeepFace.build_model(self.model, task="facial_recognition")
        DeepFace.build_model(self.detector, task="face_detector")

    # step 1 + 2: find every face, straighten it, cut it out
    def find_faces(self, img_bgr):
        objs = DeepFace.extract_faces(img_path=img_bgr, detector_backend=self.detector,
                                      enforce_detection=False, align=True,
                                      color_face="bgr", normalize_face=False)
        faces = []
        for o in objs:
            box = o["facial_area"]
            if box["w"] < self.min_face or box["h"] < self.min_face:
                continue  # too small to recognise reliably
            if o.get("confidence", 0) == 0 and box["w"] >= img_bgr.shape[1] - 1:
                continue  # no face found: DeepFace returned the whole image
            crop = np.clip(o["face"], 0, 255).astype(np.uint8)
            faces.append({"crop": crop, "box": [int(box[k]) for k in ("x", "y", "w", "h")],
                          "confidence": round(float(o.get("confidence", 0) or 0), 3)})
        return faces

    # step 3: each face -> one vector of numbers (512 for Facenet512)
    def embed(self, crops):
        if not crops:
            return np.zeros((0, 1), np.float32)
        res = DeepFace.represent(img_path=list(crops), model_name=self.model, detector_backend="skip")
        E = unit([r[0]["embedding"] for r in res])
        if self.mean is not None:
            E = unit(E - self.mean)
        return E
