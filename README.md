# FrameMark — Python Image Annotation Platform

FrameMark is a full-stack image annotation workspace for creating bounding boxes and polygons, reviewing labels, and exporting datasets as native JSON or COCO. It combines a FastAPI/OpenCV backend with a React/TypeScript annotation UI and ships as one production container.

![CI](https://github.com/aarjukumar97-spec/I-A-P/actions/workflows/ci.yml/badge.svg)

## What is included

- Image upload and OpenCV decode validation for PNG, JPEG, WebP, BMP, and TIFF
- Bounding-box and polygon annotation with server-side geometry validation
- SQLite metadata plus filesystem image persistence
- Native JSON and COCO dataset exports
- Interactive React/TypeScript SVG annotation canvas
- OpenAPI documentation at `/docs`
- Multi-stage Docker build and persistent Docker Compose volume
- Backend and frontend unit tests, coverage gates, Ruff, mypy, and ESLint
- GitHub Actions CI plus an OIDC-ready AWS deployment workflow
- Terraform for ECR, ECS Fargate, EFS, ALB, VPC, logs, and least-privilege runtime roles

## Architecture

```mermaid
flowchart LR
  Browser[React workspace] -->|REST / JSON| API[FastAPI service]
  API --> CV[OpenCV validation]
  API --> DB[(SQLite metadata)]
  API --> Files[(Image files)]
  API --> Export[JSON / COCO]
```

The production task mounts encrypted EFS at `/data`, keeping both the SQLite database and uploaded images across ECS task replacements. The Terraform service intentionally runs one task because SQLite is a single-writer database. For horizontal scaling, replace the repository with PostgreSQL and object storage before increasing the desired task count.

## Quick start with Docker

```bash
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000). Uploaded data is retained in the `annotation-data` Docker volume.

## Local development

Requirements: Python 3.12+, Node.js 22+, and npm.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e 'backend[dev]'
cd frontend && npm install && cd ..
```

Start the API and web development servers in separate terminals:

```bash
make api
make web
```

The Vite server runs on [http://localhost:5173](http://localhost:5173) and proxies `/api` to FastAPI on port 8000.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/images` | Upload an image as multipart form data |
| `GET` | `/api/images` | List images and annotation counts |
| `GET` | `/api/images/{id}` | Get image metadata and annotations |
| `GET` | `/api/images/{id}/content` | Stream original image bytes |
| `DELETE` | `/api/images/{id}` | Delete an image and its annotations |
| `POST` | `/api/annotations` | Create a box or polygon |
| `DELETE` | `/api/annotations/{id}` | Delete an annotation |
| `GET` | `/api/export/json` | Download native JSON |
| `GET` | `/api/export/coco` | Download COCO JSON |

Example bounding box:

```json
{
  "image_id": "b9f6...",
  "label": "vehicle",
  "type": "box",
  "box": { "x": 120, "y": 80, "width": 240, "height": 160 }
}
```

Example polygon:

```json
{
  "image_id": "b9f6...",
  "label": "road",
  "type": "polygon",
  "points": [{ "x": 10, "y": 500 }, { "x": 900, "y": 500 }, { "x": 450, "y": 250 }]
}
```

## Quality checks

```bash
make lint
make test
docker build -t image-annotation-platform .
```

Backend tests enforce at least 85% coverage. Frontend utility coverage thresholds are at least 90% for statements, functions, and lines, and 85% for branches.

## AWS deployment

The AWS stack is intentionally explicit: ECR stores immutable images, an ALB fronts a single ECS Fargate task, encrypted EFS persists `/data`, and CloudWatch retains application logs for 30 days.

### 1. Bootstrap an image

Create the ECR repository first or temporarily push a `bootstrap` image to an existing repository. The task definition needs an image tag during the initial Terraform apply.

```bash
cd infrastructure/terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

For a fresh account, a practical sequence is:

1. Apply the ECR resource with `terraform apply -target=aws_ecr_repository.app`.
2. Authenticate Docker and push this application as `bootstrap`.
3. Apply the complete stack with `image_tag = "bootstrap"`.

Terraform outputs the public application URL and resource names.

### 2. Configure continuous deployment

Create a GitHub environment such as `production` and configure:

- Secret `AWS_ROLE_ARN`: an IAM role trusted by GitHub's OIDC provider and permitted to push to this ECR repository, register ECS task definitions, update the service, and pass the ECS roles.
- Variable `AWS_REGION` (default `us-east-1`)
- Variable `ECR_REPOSITORY` (default `image-annotation-platform`)
- Variable `ECS_CLUSTER` (default `image-annotation-platform`)
- Variable `ECS_SERVICE` (default `image-annotation-platform`)

Run **Deploy to AWS** from the Actions tab. It builds an immutable commit-tagged image, pushes it to ECR, registers a new task definition revision, updates ECS, and waits for a stable rollout.

### Production hardening

The default stack exposes HTTP to make first deployment verifiable. Before storing sensitive images, attach an ACM certificate, add an HTTPS listener, redirect HTTP to HTTPS, restrict `allowed_cidr`, and add authentication. The platform does not pretend that an unauthenticated annotation tool is safe for confidential datasets.

## Project layout

```text
backend/                  FastAPI, OpenCV, persistence, exports, tests
frontend/                 React, TypeScript, annotation UI, tests
infrastructure/terraform/ AWS application infrastructure
.github/workflows/        CI and AWS deployment
Dockerfile                Production multi-stage image
docker-compose.yml        Local persistent deployment
```

## License

[MIT](LICENSE)

