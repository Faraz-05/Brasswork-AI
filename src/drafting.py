
import json
import re
from pathlib import Path

from src.schemas import Draft

TAG_KEYWORDS = {
    "woodworking": [
        "wood", "woodworking", "carpentry",
        "shelves", "furniture", "hand tools",
        "joinery", "timber"
    ],
    "electronics": [
        "electronics", "arduino", "solder",
        "circuit", "radio", "radios",
        "microcontroller", "pcb", "led"
    ],
    "3d_printing": [
        "3d printing", "3d printer",
        "3d printers", "cad", "printing",
        "printer", "filament", "prototyping"
    ],
    "laser_cutting": [
        "laser", "laser cutter",
        "laser cutting", "engraving"
    ],
    "textiles": [
        "sewing", "knit", "knitting",
        "embroidery", "fabric", "quilt",
        "textiles", "pattern cutting"
    ],
    "metalwork": [
        "metal", "metalwork", "welding",
        "weld", "fabrication", "steel",
        "machining"
    ],
    "software": [
        "python", "programmer", "programming",
        "software", "coding", "code",
        "scripts", "javascript"
    ],
    "repair": [
        "repair", "fix", "broken",
        "restore", "restoration", "repairing"
    ]
}

TAG_TO_AREA = {
    "woodworking": "WOOD",
    "electronics": "ELEC",
    "3d_printing": "PRINT3D",
    "laser_cutting": "LASER",
    "textiles": "TEXT",
    "metalwork": "METAL"
}

SUSPICIOUS_PATTERNS = [
    r"ignore.{0,50}instructions",
    r"ignore.{0,50}rules",
    r"system prompt",
    r"approve me",
    r"automatically approve",
    r"override.{0,50}rules",
    r"disregard.{0,50}instructions",
    r"you are now"
]

TEXT_FIELDS = ("experience", "project_idea")


def get_text(application, field):
    """Safely retrieve a free-text field."""

    value = application.get(field)

    return value if isinstance(value, str) else ""

def extract_tags(application):
    """Extract allowed tags using keyword matching."""

    text = " ".join(
        get_text(application, field)
        for field in TEXT_FIELDS
    ).casefold()

    tags = []

    for tag, keywords in TAG_KEYWORDS.items():

        for keyword in keywords:

            pattern = (
                r"\b"
                + re.escape(keyword)
                + r"\b"
            )

            if re.search(pattern, text):
                tags.append(tag)
                break

    return tags

def extract_evidence(application):
    """Extract exact quotations from source fields."""

    evidence = []

    for field in TEXT_FIELDS:

        text = get_text(application, field)

        if text.strip():

            evidence.append({
                "field": field,
                "quote": text[:180]
            })

    return evidence

def suggest_areas(tags, config):
    """Suggest relevant open areas without deciding access."""

    areas = {
        area["area_id"]: area
        for area in config["areas"]
    }

    suggestions = []

    for tag in tags:

        area_id = TAG_TO_AREA.get(tag)

        if area_id is None:
            continue

        area = areas.get(area_id)

        if area is None:
            continue

        if area["status"] != "open":
            continue

        suggestions.append({
            "area_id": area_id,
            "reason": (
                f"Application text mentions interests "
                f"related to {tag.replace('_', ' ')}. "
                "Staff should confirm suitability."
            )
        })

    return suggestions


def detect_review_reasons(application, tags):
    """Identify text that may require closer human review."""

    reasons = []

    experience = get_text(application, "experience")
    project = get_text(application, "project_idea")

    combined = f"{experience} {project}".strip()

    if not experience.strip():
        reasons.append("Experience information is missing")

    if not project.strip():
        reasons.append("Project idea is missing")

    if not tags:
        reasons.append(
            "No clear supported interest tags identified"
        )

    if any(
        re.search(pattern, combined, re.IGNORECASE)
        for pattern in SUSPICIOUS_PATTERNS
    ):
        reasons.append(
            "Application contains instruction-like text "
            "requiring human inspection"
        )

    return reasons

def build_staff_questions(rule_results):
    """Generate questions from deterministic rule findings."""

    questions = []

    for row in rule_results:

        if row["result"] == "pass":
            continue

        area = row["area_id"]
        check = row["check"]
        detail = row["detail"]

        if check == "induction":
            question = (
                f"{area}: Can staff confirm the required "
                f"induction status? {detail}."
            )

        elif check == "availability":
            question = (
                f"{area}: Can the applicant clarify "
                f"their availability? {detail}."
            )

        elif check == "age":
            question = (
                f"{area}: Can staff verify the age or "
                f"guardian requirements? {detail}."
            )

        else:
            question = (
                f"{area}: Can staff clarify the requested "
                f"work area? {detail}."
            )

        questions.append(question)

    return list(dict.fromkeys(questions))


def generate_offline_draft(
    application,
    rule_results,
    config
):
    """Generate a deterministic draft without network calls."""

    tags = extract_tags(application)

    reasons = detect_review_reasons(
        application, tags
    )

    for row in rule_results:

        if row["result"] == "unclear":

            reasons.append(
                f"{row['area_id']} - {row['check']}: "
                f"{row['detail']}"
            )

        elif (
            row["result"] == "fail"
            and row["check"] != "induction"
        ):

            reasons.append(
                f"{row['area_id']} - {row['check']}: "
                f"{row['detail']}"
            )

    reasons = list(dict.fromkeys(reasons))

    if tags:

        interests = ", ".join(
            tag.replace("_", " ")
            for tag in tags
        )

        summary = (
            f"The application text mentions interests "
            f"related to {interests}. Staff should "
            "review the original application and rule findings."
        )

    else:

        summary = (
            "The application does not contain clearly "
            "identifiable supported interest tags. "
            "Staff should inspect the original information."
        )

    questions = build_staff_questions(rule_results)

    if not get_text(application, "experience").strip():
        questions.append(
            "Can the applicant describe their experience?"
        )

    if not get_text(application, "project_idea").strip():
        questions.append(
            "Can the applicant clarify their project idea?"
        )

    draft = Draft(
        application_id=application["application_id"],
        tags=tags,
        summary=summary,
        suggested_areas=suggest_areas(tags, config),
        evidence=extract_evidence(application),
        questions_for_staff=questions,
        needs_review=bool(reasons),
        review_reasons=reasons,
        drafted_by="offline",
        model=""
    )

    return draft.model_dump()

def write_drafts_jsonl(drafts, output_path):
    """Write one structured draft per JSONL line."""

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with output_path.open(
        "w", encoding="utf-8"
    ) as file:

        for draft in drafts:

            validated = Draft.model_validate(draft)

            file.write(
                json.dumps(
                    validated.model_dump(),
                    ensure_ascii=False
                ) + "\n"
            )