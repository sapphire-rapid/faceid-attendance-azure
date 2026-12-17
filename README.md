# faceid-attendance-azure

Face-recognition attendance API (YOLOv11 + Facenet512, TensorFlow) deployed on Azure Container Apps with PostgreSQL/pgvector and GitHub Actions CI/CD.

Upload a classroom photo and get back who is present. Faces are matched against an enrolment gallery, and strangers are rejected as `UNKNOWN`. Only face embeddings are stored, never photos.

## How it works

1. A classroom photo is sent to `POST /attendance` on the Azure Container Apps HTTPS endpoint.
2. YOLOv11 detects every face, and Facenet512 (the benchmark winner) turns each one into 512 numbers.
3. Each embedding is compared with every enrolled person's average embedding. A face scoring at or above the calibrated threshold (0.682 cosine) is marked present; anything below it is `UNKNOWN`.
4. The API writes the attendance rows and returns names and bounding boxes.
5. `POST /enroll` adds a person's embedding. There's no retraining: the gallery is matched directly instead of going through a trained classifier.

## Repository layout

| Path | Contents |
| --- | --- |
| `notebooks/01_train_eval_lfw.ipynb` | Benchmarks ArcFace, Facenet512 and VGG-Face on LFW (closed-set, 10-fold verification, open-set attendance) and exports the gallery, threshold and config |
| `api/` | FastAPI service (`/health`, `/people`, `/attendance`, `/enroll`), its Dockerfile, tests, and the exported artifacts |
| `infra/` | Step-by-step Azure deploy from Cloud Shell (`deploy.sh`, `README.md`) |
| `.github/workflows/` | CI/CD: build → smoke-test on the collage → push to GHCR → roll out to Container Apps (OIDC) |
| `docs/` | Scope doc and architecture diagram |

## Status

- [x] Notebook 01 run on Colab: v1 found the open-set threshold problem, v2 fixed it
- [x] API with tests passing on the collage (5/6 enrolled named, 0 strangers named, ~200 ms on 2 CPU cores)
- [x] CI: Docker build + smoke test on every push
- [x] Deployed to Azure Container Apps (East Asia): live collage test matches the notebook, ~0.45 s per photo warm on 1 vCPU, ~1.7 s on the first call
- [ ] CD via OIDC, plus a budget alert
- [ ] PostgreSQL + pgvector so enrolments survive restarts (currently in memory)

## Run the notebook

Open `notebooks/01_train_eval_lfw.ipynb` in Google Colab and select a **T4 GPU** runtime. A full run takes about 40 minutes; `QUICK = True` gives a smoke test of about 8 minutes.

## Results

LFW, held-out data. The open-set columns use a threshold calibrated on one half of the stranger identities and are tested on the other half.

| Model | Centroid macro-F1 | LFW verification (10-fold) | Enrolled named correctly | Strangers rejected | Strangers rejected at the 1:1 threshold (v1) |
| --- | --- | --- | --- | --- | --- |
| **Facenet512 (deployed)** | 0.965 | 94.7% | **93.5%** | **95.4%** | 16.7% |
| VGG-Face | 0.950 | 93.4% | 91.4% | 97.4% | 2.6% |
| ArcFace | 0.968 | 93.7% | 89.6% | 98.8% | 6.0% |

The main lesson: a threshold tuned for 1:1 verification is far too lenient for 1:N gallery matching, so it has to be calibrated on the 1:N task itself.

## Use the API

Live: https://faceid-api.agreeablebeach-690298b3.eastasia.azurecontainerapps.io/docs. It scales to zero when idle, so the first request after a pause takes longer.

```bash
curl $APP_URL/health
curl -F "photo=@classroom.jpg" $APP_URL/attendance
curl -F "name=Jane Doe" -F "photos=@jane1.jpg" -F "photos=@jane2.jpg" $APP_URL/enroll
```

Interactive docs are at `$APP_URL/docs`. To run it locally: `cd api && pip install -r requirements.txt && pip install --no-deps deepface==0.0.106 && uvicorn app.main:app`, then `pytest tests`.

## Data and privacy

The project uses [LFW](https://vis-www.cs.umass.edu/lfw/), a public research dataset, so no private individuals' faces are processed. The deployed service stores face embeddings and attendance records only.
