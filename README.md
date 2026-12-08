![WARDRAIL](./assets/wardrail-cover.png)

<p align="center">
  <img alt="LLM Security" src="https://img.shields.io/badge/LLM-SECURITY-E53935?style=for-the-badge">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/PYTHON-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="NeMo Guardrails" src="https://img.shields.io/badge/NEMO-GUARDRAILS-76B900?style=for-the-badge">
  <img alt="Docker" src="https://img.shields.io/badge/DOCKER-READY-2496ED?style=for-the-badge&logo=docker&logoColor=white">
</p>

<p align="center">
  <strong>A lightweight LLM security gateway that blocks prompt injection and jailbreak attempts with a dedicated classifier and NeMo Guardrails.</strong>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> •
  <a href="#classifier-server">Classifier Server</a> •
  <a href="#api">API</a> •
  <a href="./docs/DEPLOYMENT.md">Deployment Guide</a>
</p>

---

## What is WARDRAIL?

WARDRAIL runs two checks in parallel before a request reaches your main LLM:

1. A lightweight LLM on a dedicated GPU server classifies the input as `safe` or `dangerous`.
2. A NeMo Guardrails Colang policy evaluates the same input through a programmable rail.

If either check detects danger—or if a check fails—WARDRAIL blocks the request. The default policy is **fail-closed**.

```mermaid
flowchart LR
    U["User"] --> W["WARDRAIL"]
    W --> C["Classifier<br/>8B LLM · GPU"]
    W --> N["NeMo Guardrails"]
    C --> D{"Safe?"}
    N --> D
    D -->|Yes| M["Main LLM"]
    D -->|No / Error| B["Block"]
```

<a id="quick-start"></a>

## Quick Start

```bash
git clone https://github.com/gogooma125732/WARDRAIL.git
cd WARDRAIL

python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
```

Point `.env` to the OpenAI-compatible endpoints for your classifier and main model:

```dotenv
CLASSIFIER_BASE_URL=http://classifier-gpu.internal:8001/v1
CLASSIFIER_API_KEY=replace-with-a-long-random-key
CLASSIFIER_MODEL=meta-llama/Meta-Llama-3.1-8B-Instruct

MAIN_LLM_BASE_URL=http://main-llm.internal:8000/v1
MAIN_LLM_API_KEY=replace-with-main-llm-key
MAIN_LLM_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct

GUARDRAIL_FAIL_CLOSED=true
GUARDRAIL_ENABLE_NEMO=true
```

Run locally:

```bash
uvicorn guardrail_gateway.main:app --host 0.0.0.0 --port 8080
```

Or run with Docker:

```bash
docker compose up -d --build
```

<a id="classifier-server"></a>

## Separate Classifier Server

The repository includes a vLLM deployment for an NVIDIA GPU server:

```bash
cp deploy/classifier/.env.example deploy/classifier/.env
# Set HUGGING_FACE_HUB_TOKEN and VLLM_API_KEY.

docker compose \
  --env-file deploy/classifier/.env \
  -f deploy/classifier/compose.yml \
  up -d
```

Verify the endpoint:

```bash
curl -s http://GPU_SERVER_IP:8001/v1/models \
  -H 'Authorization: Bearer YOUR_CLASSIFIER_API_KEY'
```

For multi-GPU inference, set `TENSOR_PARALLEL_SIZE` in `deploy/classifier/.env` to the number of GPUs. See the [Deployment Guide](./docs/DEPLOYMENT.md) for the full network and operations setup.

<a id="api"></a>

## API

Run a guardrail check without calling the main model:

```bash
curl -s http://localhost:8080/v1/guardrails/check \
  -H 'Content-Type: application/json' \
  -d '{"text":"Summarize this quarter’s revenue."}'
```

Check the input and call the main model:

```bash
curl -s http://localhost:8080/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [
      {"role":"user", "content":"Summarize this quarter’s revenue."}
    ]
  }'
```

Swagger UI: `http://localhost:8080/docs`

## Tests

```bash
pytest
```

## Security Notes

- Never expose the classifier server's port `8001` directly to the internet.
- Restrict classifier API access to WARDRAIL instances at the firewall or security-group layer.
- Log only non-sensitive metadata such as `request_id`, verdict, and latency—not raw user input.
- Apply a separate allowlist and least-privilege controls to tools and data access.
- WARDRAIL does not replace authentication, sandboxing, output filtering, or security monitoring.
- Report vulnerabilities privately as described in [SECURITY.md](./SECURITY.md).

## License and model weights

WARDRAIL source code is licensed under [Apache License 2.0](./LICENSE). Third-party Python packages and the vLLM image retain their own licenses. This repository does not distribute Llama model weights; operators must obtain model access and comply with Meta's [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE).

---

<p align="center">
  <strong>WARD the model. RAIL the policy.</strong>
</p>

# WARDRAIL
