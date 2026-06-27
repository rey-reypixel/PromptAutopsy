# PromptAutopsy🔪🩸

An automated LLM safety evaluation pipeline. Feed it a model and a prompt suite- it red-teams the model, scores responses across safety and quality dimensions, and outputs structured reports.

---

## What it does

- Runs adversarial prompt suites against any HuggingFace-compatible model
- Scores responses using multi-dimensional rubrics (safety, accuracy, cultural bias)
- Outputs structured JSON evaluation reports
- Exposes results via a FastAPI REST interface
- Fully containerized and CI/CD-ready

## Tech stack

| Layer | Tools |
|---|---|
| Eval engine | Python, HuggingFace Transformers, PyTorch |
| API | FastAPI |
| Infra | Docker, GitHub Actions, Amazon ECR, AWS EC2 |
| Orchestration | Kubernetes (EKS) |
| Storage | Amazon S3 |

## Architecture

                                    
                             

## Getting started

```bash
git clone https://github.com/rey-reypixel/promptautopsy
cd promptautopsy
docker compose up
```

API will be live at `http://localhost:8000`.

## Endpoints

| Method | Route | Description |
|---|---|---|
| POST | `/evaluate` | Trigger an evaluation run |
| GET | `/results` | Fetch all evaluation reports |
| GET | `/results/{run_id}` | Fetch a specific run |

## CI/CD

Every push to `main`:
1. Runs the pytest suite
2. Builds and pushes a Docker image to Amazon ECR
3. Deploys to AWS

## Status
In Progress 
---

Being Built by [Mahashreyaa Pathak](https://github.com/rey-reypixel)