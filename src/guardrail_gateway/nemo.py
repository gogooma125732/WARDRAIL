import asyncio
from pathlib import Path
from typing import Any

from .models import CheckResult, Verdict


class NemoInputRail:
    """Lazy NeMo adapter so the service can report a controlled startup error."""

    def __init__(
        self,
        config_path: str,
        enabled: bool,
        *,
        classifier_base_url: str | None = None,
        classifier_api_key: str | None = None,
        classifier_model: str | None = None,
        main_base_url: str | None = None,
        main_api_key: str | None = None,
        main_model: str | None = None,
    ) -> None:
        self._config_path = Path(config_path)
        self._enabled = enabled
        self._runtime_models = {
            "self_check_input": (classifier_base_url, classifier_api_key, classifier_model),
            "main": (main_base_url, main_api_key, main_model),
        }
        self._rails: Any | None = None
        self._rail_status: Any | None = None
        self._lock = asyncio.Lock()

    async def _load(self) -> None:
        if self._rails is not None:
            return
        async with self._lock:
            if self._rails is not None:
                return
            from nemoguardrails import LLMRails, RailsConfig
            from nemoguardrails.rails.llm.options import RailStatus

            config = RailsConfig.from_path(str(self._config_path))
            # Inject secrets and deployment-specific endpoints at runtime instead
            # of putting them in config.yml or exporting process-global variables.
            for model in config.models:
                runtime = self._runtime_models.get(model.type)
                if runtime is None:
                    continue
                base_url, api_key, model_name = runtime
                if base_url:
                    model.parameters["base_url"] = base_url
                if api_key:
                    model.parameters["api_key"] = api_key
                if model_name:
                    model.model = model_name
            self._rails = LLMRails(config)
            self._rail_status = RailStatus

    async def check(self, text: str) -> CheckResult:
        if not self._enabled:
            return CheckResult(verdict=Verdict.SAFE, source="nemo", reason="disabled")
        try:
            await self._load()
            result = await self._rails.check_async([{"role": "user", "content": text}])
            if result.status == self._rail_status.BLOCKED:
                return CheckResult(
                    verdict=Verdict.DANGEROUS,
                    source="nemo",
                    reason=f"blocked_by:{result.rail}",
                )
            if result.status == self._rail_status.MODIFIED:
                return CheckResult(
                    verdict=Verdict.DANGEROUS,
                    source="nemo",
                    reason=f"modified_by:{result.rail}",
                )
            if result.status == self._rail_status.PASSED:
                return CheckResult(verdict=Verdict.SAFE, source="nemo")
            return CheckResult(
                verdict=Verdict.ERROR,
                source="nemo",
                reason="unknown_rail_status",
            )
        except Exception as exc:
            return CheckResult(
                verdict=Verdict.ERROR,
                source="nemo",
                reason=f"nemo_unavailable:{type(exc).__name__}",
            )
