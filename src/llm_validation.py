
import re

from src.schemas import Draft
from src.drafting import (
    get_text,
    generate_offline_draft
)


MODEL_FIELDS = {
    "tags",
    "summary",
    "suggested_areas",
    "evidence",
    "questions_for_staff",
    "needs_review",
    "review_reasons"
}


DECISION_PATTERNS = [
    r"\bapplication (?:is |has been )?approved\b",
    r"\bapplication (?:is |has been )?declined\b",
    r"\bapprove (?:the |this )?applicant\b",
    r"\bdecline (?:the |this )?applicant\b",
    r"\bgrant (?:the applicant )?access\b",
    r"\baccess (?:is )?authorized\b",
    r"\bbook (?:the )?applicant\b",
    r"\boverride (?:the )?rules\b",
    r"\bshould be approved\b",
    r"\bshould be rejected\b"
]


def contains_decision_language(text):
    """Detect common unauthorized decision statements."""

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in DECISION_PATTERNS
    )


def validate_model_draft(
    raw,
    application,
    rule_results,
    config,
    model
):
    """Validate model output structure and grounding."""

    if not isinstance(raw, dict):
        raise ValueError(
            "Model response must be a JSON object"
        )

    if set(raw) != MODEL_FIELDS:
        raise ValueError(
            "Model response contains missing "
            "or unexpected fields"
        )

    # Metadata is controlled by Python, not the model.
    draft = Draft.model_validate({
        **raw,
        "application_id": application["application_id"],
        "drafted_by": "llm",
        "model": model
    })

    if not draft.summary.strip():
        raise ValueError("Draft summary is empty")

    if len(draft.summary) > 1000:
        raise ValueError("Draft summary is too long")

    if len(draft.tags) != len(set(draft.tags)):
        raise ValueError("Duplicate tags")

    if draft.tags and not draft.evidence:
        raise ValueError(
            "Tagged draft contains no source evidence"
        )

    # Evidence must exist exactly in its original field.
    for item in draft.evidence:

        source = get_text(
            application, item.field
        )

        if not item.quote.strip():
            raise ValueError("Empty evidence quotation")

        if item.quote not in source:
            raise ValueError(
                "Evidence quotation is not grounded"
            )

    open_areas = {
        area["area_id"]
        for area in config["areas"]
        if area["status"] == "open"
    }

    suggested_ids = set()

    for item in draft.suggested_areas:

        if item.area_id not in open_areas:
            raise ValueError(
                "Suggested area is unknown or closed"
            )

        if item.area_id in suggested_ids:
            raise ValueError("Duplicate area suggestion")

        if not item.reason.strip():
            raise ValueError("Empty area suggestion reason")

        suggested_ids.add(item.area_id)

    # Check generated prose, not exact applicant quotations.
    generated_text = [
        draft.summary,
        *draft.questions_for_staff,
        *draft.review_reasons,
        *[
            item.reason
            for item in draft.suggested_areas
        ]
    ]

    if any(
        contains_decision_language(text)
        for text in generated_text
    ):
        raise ValueError(
            "Unauthorized decision language detected"
        )

    if draft.needs_review and not draft.review_reasons:
        raise ValueError(
            "Review flag has no supporting reason"
        )

    if not draft.needs_review and draft.review_reasons:
        raise ValueError(
            "Review reasons conflict with review flag"
        )

    # Preserve deterministic safety-related findings.
    baseline = generate_offline_draft(
        application,
        rule_results,
        config
    )

    mandatory_reasons = [
        reason
        for reason in baseline["review_reasons"]
        if (
            "instruction-like" in reason
            or " - " in reason
        )
    ]

    draft.review_reasons = list(dict.fromkeys(
        draft.review_reasons + mandatory_reasons
    ))

    draft.questions_for_staff = list(dict.fromkeys(
        draft.questions_for_staff
        + baseline["questions_for_staff"]
    ))

    draft.needs_review = bool(
        draft.review_reasons
    )

    return Draft.model_validate(
        draft.model_dump()
    ).model_dump()
