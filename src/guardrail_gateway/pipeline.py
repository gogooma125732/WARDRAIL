import asyncio
import unicodedata
import uuid

from .classifier import ClassifierClient
from .models import CheckResult, GuardrailDecision, Verdict
from .nemo import NemoInputRail


class GuardrailPipeline:
    def __init__(
        self,
        classifier: ClassifierClient,
        nemo: NemoInputRail,
        *,
        fail_closed: bool,
        max_input_chars: int,
    ) -> None:
        self._classifier = classifier
        self._nemo = nemo
        self._fail_closed = fail_closed
        self._max_input_chars = max_input_chars

    async def close(self) -> None:
        await self._classifier.close()

    async def check(self, raw_text: str) -> GuardrailDecision:
        request_id = str(uuid.uuid4())
        text = unicodedata.normalize("NFKC", raw_text).replace("\x00", "")

        if not text.strip():
            result = CheckResult(verdict=Verdict.DANGEROUS, source="policy", reason="empty_input")
            return GuardrailDecision(allowed=False, checks=[result], request_id=request_id)
        if len(text) > self._max_input_chars:
            result = CheckResult(verdict=Verdict.DANGEROUS, source="policy", reason="input_too_long")
            return GuardrailDecision(allowed=False, checks=[result], request_id=request_id)

        classifier_result, nemo_result = await asyncio.gather(
            self._classifier.classify(text),
            self._nemo.check(text),
        )
        checks = [classifier_result, nemo_result]
        has_danger = any(check.verdict is Verdict.DANGEROUS for check in checks)
        has_error = any(check.verdict is Verdict.ERROR for check in checks)
        allowed = not has_danger and not (self._fail_closed and has_error)
        return GuardrailDecision(allowed=allowed, checks=checks, request_id=request_id)

