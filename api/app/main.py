"""FaceID attendance API.

GET  /            the web page (upload a class photo, enroll students)
POST /attendance  one classroom photo  -> who is present (+ UNKNOWN faces)
POST /enroll      a name + 1-5 photos -> adds that person to the gallery
GET  /people      who is enrolled
GET  /health      liveness check (used by Azure)

Photos are processed in memory and never stored.
"""
import os
import time
from contextlib import asynccontextmanager
from typing import List

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .gallery import Gallery
from .recognizer import Recognizer

ARTIFACTS = os.getenv("ARTIFACTS_DIR", os.path.join(os.path.dirname(__file__), "..", "artifacts"))
STATIC = os.path.join(os.path.dirname(__file__), "static")
MAX_BYTES = 10 * 1024 * 1024
PLACEHOLDER_NAMES = {"string", "name", "test", "none", "null"}
state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    rec = Recognizer(ARTIFACTS)
    rec.warmup()  # load models before the first request
    state["rec"] = rec
    state["gallery"] = Gallery.from_npz(os.path.join(ARTIFACTS, "gallery.npz"))
    yield


app = FastAPI(title="FaceID Attendance API", version="1.0", lifespan=lifespan)


async def read_image(upload: UploadFile):
    data = await upload.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"{upload.filename}: larger than 10 MB")
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(400, f"{upload.filename}: not a readable image")
    return img


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/sample.jpg", include_in_schema=False)
def sample():
    """The test collage from notebook 01: 6 enrolled people + 2 strangers."""
    return FileResponse(os.path.join(ARTIFACTS, "collage.jpg"), media_type="image/jpeg")


@app.get("/health")
def health():
    rec, gal = state["rec"], state["gallery"]
    return {"status": "ok", "model": rec.model, "detector": rec.detector,
            "threshold": rec.threshold, "enrolled": len(gal)}


@app.get("/people")
def people():
    return {"enrolled": sorted(state["gallery"].names)}


@app.post("/attendance")
async def attendance(photo: UploadFile = File(...)):
    t0 = time.perf_counter()
    rec, gal = state["rec"], state["gallery"]
    img = await read_image(photo)
    faces = rec.find_faces(img)
    E = rec.embed([f["crop"] for f in faces])
    results = []
    for f, (name, score) in zip(faces, gal.match(E, rec.threshold)):
        results.append({"name": name or "UNKNOWN", "score": round(score, 3),
                        "box": f["box"], "detector_confidence": f["confidence"]})
    present = sorted({r["name"] for r in results if r["name"] != "UNKNOWN"})
    return {"present": present,
            "unknown_faces": sum(r["name"] == "UNKNOWN" for r in results),
            "faces": results,
            "threshold": rec.threshold,
            "elapsed_ms": round(1000 * (time.perf_counter() - t0))}


@app.post("/enroll")
async def enroll(name: str = Form(...), photos: List[UploadFile] = File(...)):
    name = " ".join(name.split())
    if not name or name.lower() in PLACEHOLDER_NAMES:
        raise HTTPException(400, "Enter the student's real name.")
    if len(name) > 60:
        raise HTTPException(400, "Names can be at most 60 characters.")
    if not 1 <= len(photos) <= 5:
        raise HTTPException(400, "Send between 1 and 5 photos.")
    rec, gal = state["rec"], state["gallery"]
    crops = []
    for p in photos:
        faces = rec.find_faces(await read_image(p))
        if not faces:
            raise HTTPException(422, f"No face found in {p.filename}. Use a clear, front-facing photo.")
        # enrolment photos should show one person: use the largest face
        crops.append(max(faces, key=lambda f: f["box"][2] * f["box"][3])["crop"])
    gal.enroll(name, rec.embed(crops))
    return {"enrolled": name, "photos_used": len(crops), "gallery_size": len(gal)}
