
import json
import logging
import os
import time

from dotenv import load_dotenv
from openai import OpenAI, APIError, APIStatusError

from src.prompts import build_messages
from src.llm_validation import validate_model_draft
from src.drafting import generate_offline_draft


logger = logging.getLogger(__name__)


def parse_json_response(content):
    """Parse JSON responses, including optional code fences."""

    if not isinstance(content, str):
        raise ValueError("Empty model response")

    content = content.strip()

    if content.startswith("```") and content.endswith("```"):
        lines = content.splitlines()
        content = "\n".join(lines[1:-1]).strip()

    result = json.loads(content)

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")

    return result


class LLMDrafter:

    def __init__(
        self,
        client,
        model,
        max_attempts=5,
        request_interval=0
    ):
        self.client = client
        self.model = model
        self.max_attempts = max_attempts
        self.request_interval = request_interval

        self.last_request_time = None

        self.total_requests = 0
        self.total_tokens = 0
        self.rate_limit_errors = 0

    @classmethod
    def from_env(cls):
        """Initialize the configured model provider."""

        load_dotenv()

        base_url = os.getenv("LLM_BASE_URL", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()
        api_key = os.getenv("LLM_API_KEY", "").strip()

        request_interval = float(
            os.getenv("LLM_REQUEST_INTERVAL") or "15"
        )

        max_attempts = int(
            os.getenv("LLM_MAX_ATTEMPTS") or "5"
        )

        if not all([base_url, model, api_key]):
            raise ValueError(
                "Configure LLM_BASE_URL, LLM_MODEL "
                "and LLM_API_KEY, or use --offline"
            )

        if request_interval < 0 or max_attempts < 1:
            raise ValueError("Invalid LLM retry configuration")

        client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=60.0,
            max_retries=0
        )

        return cls(
            client=client,
            model=model,
            max_attempts=max_attempts,
            request_interval=request_interval
        )

    def wait_for_request_slot(self):
        """Maintain a minimum interval between API requests."""

        if self.last_request_time is not None:

            elapsed = (
                time.monotonic() - self.last_request_time
            )

            remaining = self.request_interval - elapsed

            if remaining > 0:
                time.sleep(remaining)

        self.last_request_time = time.monotonic()

    def get_retry_delay(self, error, attempt):
        """Respect provider retry headers when available."""

        if isinstance(error, APIStatusError):

            retry_after = error.response.headers.get(
                "retry-after"
            )

            if retry_after:

                try:
                    return max(0, float(retry_after)) + 1

                except (ValueError, TypeError):
                    pass

            if error.status_code == 429:
                return min(15 * (2 ** attempt), 120)

        return min(2 ** attempt, 30)

    def generate(
        self,
        application,
        rule_results,
        config
    ):
        """Generate a validated draft or offline fallback."""

        messages = build_messages(
            application,
            rule_results,
            config
        )

        failure_type = "UnknownError"

        for attempt in range(self.max_attempts):

            try:

                self.wait_for_request_slot()

                self.total_requests += 1

                response = (
                    self.client.chat.completions.create(
                        model=self.model,
                        messages=messages
                    )
                )

                usage = getattr(response, "usage", None)

                if usage is not None:

                    tokens = getattr(
                        usage, "total_tokens", 0
                    )

                    if isinstance(tokens, int):
                        self.total_tokens += tokens

                if not response.choices:
                    raise ValueError(
                        "Model returned no choices"
                    )

                content = (
                    response.choices[0].message.content
                )

                raw = parse_json_response(content)

                return validate_model_draft(
                    raw,
                    application,
                    rule_results,
                    config,
                    self.model
                )

            except (APIError, ValueError) as error:

                failure_type = type(error).__name__

                status_code = getattr(
                    error, "status_code", None
                )

                logger.warning(
                    "Draft attempt %s/%s failed for %s: %s "
                    "(HTTP status: %s)",
                    attempt + 1,
                    self.max_attempts,
                    application["application_id"],
                    failure_type,
                    status_code
                )

                if isinstance(error, APIStatusError):

                    logger.warning(
                        "Provider error code: %s",
                        getattr(error, "code", None)
                    )

                    if status_code in {
                        400, 401, 403, 404, 413, 422
                    }:
                        break

                    if status_code == 429:
                        self.rate_limit_errors += 1

                elif isinstance(error, ValueError):

                    logger.warning(
                        "Model response failed parsing or validation"
                    )

                if attempt + 1 < self.max_attempts:

                    delay = self.get_retry_delay(
                        error, attempt
                    )

                    # Avoid waiting indefinitely for exhausted quotas.
                    if delay > 120:
                        logger.warning(
                            "Provider requires a long cooldown. "
                            "Using offline fallback."
                        )
                        break

                    logger.warning(
                        "Retrying after %.1f seconds",
                        delay
                    )

                    time.sleep(delay)

        fallback = generate_offline_draft(
            application,
            rule_results,
            config
        )

        fallback["drafted_by"] = "offline_fallback"
        fallback["model"] = ""
        fallback["needs_review"] = True

        fallback["review_reasons"].append(
            "LLM drafting failed; offline fallback "
            f"used ({failure_type})"
        )

        return fallback

    def get_statistics(self):
        """Return observed API usage statistics."""

        return {
            "total_api_requests": self.total_requests,
            "total_api_tokens": self.total_tokens,
            "rate_limit_errors": self.rate_limit_errors
        }
