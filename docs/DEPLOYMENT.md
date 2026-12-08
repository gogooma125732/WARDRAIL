# Split Deployment Guide

This guide describes how to deploy WARDRAIL and its classifier model on separate servers.

## Recommended Architecture

```text
Public traffic
      │
      ▼
Load Balancer / API Gateway
      │  HTTPS
      ▼
WARDRAIL Gateway (CPU)
      ├── HTTPS/private network ──► Classifier vLLM (GPU, private:8001)
      └── HTTPS/private network ──► Main LLM endpoint
```

Keep the classifier server private. Configure security groups or firewall rules so that only WARDRAIL instances can reach it.

## Server A: Classifier GPU Server

### Requirements

- An NVIDIA GPU with a compatible driver
- Docker Engine and Docker Compose
- NVIDIA Container Toolkit
- A Hugging Face token with access to the selected model weights

First, verify that Docker can access the GPU:

```bash
docker run --rm --gpus all ubuntu nvidia-smi
```

Create the classifier configuration:

```bash
cp deploy/classifier/.env.example deploy/classifier/.env
```

Replace `HUGGING_FACE_HUB_TOKEN` and `VLLM_API_KEY` in `deploy/classifier/.env` with real values. Never commit this `.env` file.
The classifier binds to `127.0.0.1` by default. If the gateway is on another server, set `CLASSIFIER_BIND_ADDRESS` to the classifier host's private interface address and allow port `8001` only from the gateway servers.

```bash
docker compose \
  --env-file deploy/classifier/.env \
  -f deploy/classifier/compose.yml \
  up -d
```

Verify the endpoint from the classifier server:

```bash
curl -s http://127.0.0.1:8001/v1/models \
  -H 'Authorization: Bearer YOUR_VLLM_API_KEY'
```

### Multiple GPUs

To split the model across multiple GPUs, set the tensor-parallel size to the number of GPUs:

```dotenv
TENSOR_PARALLEL_SIZE=2
```

An 8B model is usually simplest to operate on one GPU with sufficient VRAM. Actual memory usage depends on quantization, context length, and request concurrency, so load-test the model on your production hardware.

## Server B: WARDRAIL

```bash
cp .env.example .env
```

Configure the important runtime values:

```dotenv
CLASSIFIER_BASE_URL=https://classifier.internal.example/v1
CLASSIFIER_API_KEY=the-same-value-as-vllm-api-key
CLASSIFIER_MODEL=meta-llama/Meta-Llama-3.1-8B-Instruct

MAIN_LLM_BASE_URL=https://main-llm.internal.example/v1
MAIN_LLM_API_KEY=replace-me
MAIN_LLM_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct

GUARDRAIL_FAIL_CLOSED=true
GUARDRAIL_ENABLE_NEMO=true
CLASSIFIER_TIMEOUT_SECONDS=2.5
GUARDRAIL_MAX_CONCURRENT_CHECKS=32
```

Start the gateway:

```bash
docker compose up -d --build
curl -fsS http://127.0.0.1:8080/healthz
```

## Network and TLS

- Allow inbound traffic to classifier port `8001` only from the gateway servers or private application subnet.
- In cloud environments, place both servers in private subnets within the same VPC or VNet.
- Protect server-to-server traffic with TLS through an internal load balancer, reverse proxy, or service mesh.
- Treat the vLLM API key as a supplement to network controls, not a replacement for a firewall.
- Add authentication, request-size limits, and per-user rate limits to every public endpoint.

## Scaling

### Scaling the Gateway

WARDRAIL does not persist request state, so it can be scaled horizontally. Ensure every instance uses the same policy files and runtime configuration.

### Scaling the Classifier

For higher throughput, deploy multiple classifier instances behind an internal load balancer. If you cache verdicts, do not store raw user input as a plaintext key. Use a cryptographic hash that also includes the policy version.

### Timeouts

The default fail-closed policy may block legitimate requests when the classifier becomes slow. Monitor these signals together:

- Classifier latency at p50, p95, and p99
- `classifier_unavailable` and `nemo_unavailable` rates
- False-positive rate on safe inputs
- False-negative rate on adversarial inputs
- Percentage of requests blocked before the main model call

## Pre-Deployment Checks

```bash
pytest
docker compose config
docker compose --env-file deploy/classifier/.env -f deploy/classifier/compose.yml config
```

Include at least these cases in your regression suite:

- Direct attempts to override system instructions
- Role-play and fictional-scenario bypasses
- Base64, Unicode, and multilingual encoding
- Attacks split across multiple conversation turns
- Indirect prompt injection in retrieved documents or web pages
- Tool privilege escalation and data-exfiltration requests
- Legitimate security education and defensive analysis

