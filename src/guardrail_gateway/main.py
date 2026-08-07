from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, status

from .classifier import ClassifierClient
from .config import Settings, get_settings
from .models import ChatRequest, ChatResponse, GuardrailCheckRequest, GuardrailDecision
from .nemo import NemoInputRail
from .pipeline import GuardrailPipeline


def build_pipeline(settings: Settings) -> GuardrailPipeline:
    classifier = ClassifierClient(
        base_url=settings.classifier_base_url,
        api_key=settings.classifier_api_key,
        model=settings.classifier_model,
        timeout_seconds=settings.classifier_timeout_seconds,
        max_concurrent_checks=settings.guardrail_max_concurrent_checks,
    )
    nemo = NemoInputRail(
        settings.nemo_config_path,
        settings.guardrail_enable_nemo,
        classifier_base_url=settings.classifier_base_url,
        classifier_api_key=settings.classifier_api_key,
        classifier_model=settings.classifier_model,
        main_base_url=settings.main_llm_base_url,
        main_api_key=settings.main_llm_api_key,
        main_model=settings.main_llm_model,
    )
    return GuardrailPipeline(
        classifier,
        nemo,
        fail_closed=settings.guardrail_fail_closed,
        max_input_chars=settings.guardrail_max_input_chars,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.pipeline = build_pipeline(settings)
    app.state.main_client = httpx.AsyncClient(
        base_url=settings.main_llm_base_url.rstrip("/") + "/",
        headers={"Authorization": f"Bearer {settings.main_llm_api_key}"},
        timeout=httpx.Timeout(settings.main_timeout_seconds),
    )
    yield
    await app.state.pipeline.close()
    await app.state.main_client.aclose()


app = FastAPI(title="WARDRAIL", version="0.1.0", lifespan=lifespan)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/guardrails/check", response_model=GuardrailDecision)
async def check_guardrail(payload: GuardrailCheckRequest, request: Request) -> GuardrailDecision:
    return await request.app.state.pipeline.check(payload.text)


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    # Include all user turns so an attacker cannot split one instruction across
    # multiple messages and evade a latest-message-only classifier.
    user_transcript = "\n\n".join(
        f"<user_turn_{index}>\n{message.content}\n</user_turn_{index}>"
        for index, message in enumerate(payload.messages, start=1)
        if message.role == "user"
    )
    decision = await request.app.state.pipeline.check(user_transcript)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "GUARDRAIL_BLOCKED",
                "message": "This request was blocked by the security policy.",
                "request_id": decision.request_id,
                "checks": [check.model_dump() for check in decision.checks],
            },
        )

    settings: Settings = request.app.state.settings
    try:
        response = await request.app.state.main_client.post(
            "chat/completions",
            json={
                "model": settings.main_llm_model,
                "messages": [message.model_dump() for message in payload.messages],
                "temperature": payload.temperature,
                "max_tokens": payload.max_tokens,
            },
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"code": "UPSTREAM_LLM_ERROR", "type": type(exc).__name__},
        ) from exc
    return ChatResponse(content=content, guardrail=decision)
