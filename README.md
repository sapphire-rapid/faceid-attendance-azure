# faceid-attendance-azure

Face-recognition attendance API (YOLOv11 + ArcFace, TensorFlow) deployed on Azure Container Apps with PostgreSQL/pgvector and GitHub Actions CI/CD.

Upload a classroom photo and get back who is present. Faces are matched against an enrolment gallery, and strangers are rejected as `UNKNOWN`. Only face embeddings are stored, never photos.

## How it works

1. A classroom photo is sent to `POST /attendance` on the Azure Container Apps HTTPS endpoint.
2. YOLOv11 detects every face, and the benchmark-winning model (ArcFace or VGG-Face) embeds each one.
3. Each embedding is compared with enrolled embeddings in PostgreSQL by pgvector cosine search. A face above the threshold learned on LFW pairs is marked present; anything below it is `UNKNOWN`.
4. The API writes the attendance rows and returns names and bounding boxes.
5. `POST /enroll` adds a person's embedding. There's no retraining: the gallery is matched directly instead of going through a trained classifier.

## Repository layout

| Path | Contents |
| --- | --- |
| `notebooks/01_train_eval_lfw.ipynb` | Trains and benchmarks on LFW: ArcFace vs VGG-Face, FCNN vs nearest-centroid, the 10-fold verification threshold and the open-set test. Exports `artifacts.zip`. |
| `api/` | FastAPI service (`/health`, `/enroll`, `/attendance`) and its Dockerfile |
| `infra/` | Azure provisioning scripts (az CLI; Terraform later) |
| `.github/workflows/` | CI/CD: build → push to GHCR → deploy to Container Apps (OIDC) |
| `docs/` | Scope doc and architecture diagram |

## Status

- [ ] Notebook 01 run on Colab, `artifacts.zip` exported
- [ ] API running locally with Postgres + pgvector (docker compose)
- [ ] Deployed to Azure Container Apps
- [ ] CI/CD with GitHub Actions
- [ ] Monitoring (Application Insights) and a budget alert

## Run the notebook

Open `notebooks/01_train_eval_lfw.ipynb` in Google Colab and select a **T4 GPU** runtime. A full run takes about 40 minutes; `QUICK = True` gives a smoke test of about 8 minutes.

## Results

_Filled in from `metrics.json` after the first full run._

| Model | FCNN macro-F1 | Centroid macro-F1 | LFW verification | Unknown-reject |
| --- | --- | --- | --- | --- |
| ArcFace | – | – | – | – |
| VGG-Face | – | – | – | – |

## Data and privacy

The project uses [LFW](https://vis-www.cs.umass.edu/lfw/), a public research dataset, so no private individuals' faces are processed. The deployed service stores face embeddings and attendance records only.
