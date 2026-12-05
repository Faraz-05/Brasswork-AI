
import csv
import json

from collections import defaultdict
from pathlib import Path

from src.validation import load_applications
from src.deduplication import deduplicate_applications
from src.schemas import Draft


def load_rule_results(file_path):
    """Load and group rule results by application ID."""

    grouped = defaultdict(list)

    with Path(file_path).open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            grouped[
                row["application_id"]
            ].append(row)

    return dict(grouped)


def load_drafts(file_path):
    """Load schema-validated application drafts."""

    drafts = {}

    with Path(file_path).open(
        "r",
        encoding="utf-8"
    ) as file:

        for line in file:

            if not line.strip():
                continue

            raw = json.loads(line)

            draft = Draft.model_validate(
                raw
            ).model_dump()

            app_id = draft["application_id"]

            if app_id in drafts:
                raise ValueError(
                    f"Duplicate draft for {app_id}"
                )

            drafts[app_id] = draft

    return drafts


def load_review_data(
    input_dir="data",
    output_dir="output"
):
    """Combine current applications and generated outputs."""

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    applications_path = (
        input_dir / "applications.jsonl"
    )

    rules_path = (
        output_dir / "rule_checks.csv"
    )

    drafts_path = (
        output_dir / "drafts.jsonl"
    )

    for path in [
        applications_path,
        rules_path,
        drafts_path
    ]:

        if not path.is_file():
            raise FileNotFoundError(path)

    valid, _ = load_applications(
        applications_path
    )

    current, _ = deduplicate_applications(
        valid
    )

    rules = load_rule_results(rules_path)

    drafts = load_drafts(drafts_path)

    current_ids = {
        application["application_id"]
        for application in current
    }

    if set(drafts) != current_ids:
        raise ValueError(
            "Draft IDs do not match current applications. "
            "Run the pipeline again."
        )

    if set(rules) != current_ids:
        raise ValueError(
            "Rule result IDs do not match current applications. "
            "Run the pipeline again."
        )

    review_records = []

    for application in current:

        app_id = application["application_id"]

        review_records.append({
            "application_id": app_id,
            "application": application,
            "rule_results": rules[app_id],
            "draft": drafts[app_id]
        })

    return review_records


def filter_applications(
    records,
    decisions=None,
    search="",
    area=None,
    tag=None,
    status="all",
    needs_review_only=False,
    draft_source=None
):
    """Filter applications for staff review."""

    decisions = decisions or {}

    search = search.strip().casefold()

    filtered = []

    for record in records:

        app_id = record["application_id"]

        application = record["application"]

        draft = record["draft"]

        applicant = application.get(
            "applicant", {}
        )

        searchable_text = (
            f"{app_id} "
            f"{applicant.get('name', '')}"
        ).casefold()

        if search and search not in searchable_text:
            continue

        if area and area not in application.get(
            "requested_areas", []
        ):
            continue

        if tag and tag not in draft["tags"]:
            continue

        if status == "pending" and app_id in decisions:
            continue

        if status == "reviewed" and app_id not in decisions:
            continue

        if (
            needs_review_only
            and not draft["needs_review"]
        ):
            continue

        if (
            draft_source
            and draft["drafted_by"] != draft_source
        ):
            continue

        filtered.append(record)

    return filtered
