# Scope: face-recognition attendance on Azure

## Problem

Taking attendance by roll call costs class time and is easy to fake. A single classroom photo should be enough to mark who is present.

## First version

- One HTTPS endpoint that takes a classroom photo and returns who is present plus the unknown faces.
- Enrolment through an API call, with no retraining.
- Runs on Azure Container Apps and scales to zero when idle.

## Success metrics

| Metric | Target | Measured |
| --- | --- | --- |
| LFW verification accuracy (deployed model) | ≥ 98% | – |
| Known face → correct name, above threshold | ≥ 95% | – |
| Stranger correctly rejected | ≥ 95% | – |
| p95 latency, one 8-face photo | < 2 s warm | – |
| Monthly cost while idle | < ₹500 | – |

## Migration framing (7 Rs)

The original system was a local Python pipeline. It's being **replatformed**: the same model logic, containerised and moved onto managed services (Container Apps, PostgreSQL Flexible, Key Vault). **Refactor** was ruled out because there's no need to split the system into microservices at this scale. **Rehost** onto a VM was ruled out because a VM can't scale to zero, so it would cost money while idle, and it would mean patching the OS.

## Privacy design

- The data is public (LFW), so no classmates' biometrics are used.
- Only embeddings and attendance rows are stored. Uploaded photos are processed in memory and never persisted.
- Secrets live in Key Vault and are read through a managed identity, so there are no credentials in the code or the repo.

## Out of scope for the first version

Liveness and anti-spoofing, multi-camera video, a UI, and the TFLite edge client (planned next).
