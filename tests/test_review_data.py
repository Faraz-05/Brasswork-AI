
import json

import pytest

from src.review_data import (
    load_review_data,
    load_drafts,
    filter_applications
)

from pipeline import run_pipeline


@pytest.fixture
def records():

    return [
        {
            "application_id": "APP-001",
            "application": {
                "applicant": {
                    "name": "Test Applicant One"
                },
                "requested_areas": ["WOOD"]
            },
            "rule_results": [],
            "draft": {
                "tags": ["woodworking"],
                "needs_review": False,
                "drafted_by": "llm"
            }
        },
        {
            "application_id": "APP-002",
            "application": {
                "applicant": {
                    "name": "Test Applicant Two"
                },
                "requested_areas": ["ELEC"]
            },
            "rule_results": [],
            "draft": {
                "tags": ["electronics"],
                "needs_review": True,
                "drafted_by": "offline_fallback"
            }
        }
    ]


def test_no_filters(records):

    assert len(
        filter_applications(records)
    ) == 2


def test_search_by_id(records):

    result = filter_applications(
        records,
        search="APP-001"
    )

    assert len(result) == 1

    assert result[0]["application_id"] == "APP-001"


def test_case_insensitive_search(records):

    result = filter_applications(
        records,
        search="app-002"
    )

    assert len(result) == 1


def test_search_by_name(records):

    result = filter_applications(
        records,
        search="Applicant One"
    )

    assert len(result) == 1


def test_filter_by_area(records):

    result = filter_applications(
        records,
        area="ELEC"
    )

    assert result[0]["application_id"] == "APP-002"


def test_filter_by_tag(records):

    result = filter_applications(
        records,
        tag="woodworking"
    )

    assert len(result) == 1


def test_filter_pending(records):

    decisions = {
        "APP-001": {
            "decision": "book_induction"
        }
    }

    result = filter_applications(
        records,
        decisions=decisions,
        status="pending"
    )

    assert len(result) == 1

    assert result[0]["application_id"] == "APP-002"


def test_filter_reviewed(records):

    decisions = {
        "APP-001": {
            "decision": "book_induction"
        }
    }

    result = filter_applications(
        records,
        decisions=decisions,
        status="reviewed"
    )

    assert len(result) == 1

    assert result[0]["application_id"] == "APP-001"


def test_filter_flagged(records):

    result = filter_applications(
        records,
        needs_review_only=True
    )

    assert len(result) == 1

    assert result[0]["application_id"] == "APP-002"


def test_filter_draft_source(records):

    result = filter_applications(
        records,
        draft_source="offline_fallback"
    )

    assert len(result) == 1


def test_combined_filters(records):

    result = filter_applications(
        records,
        area="ELEC",
        tag="electronics",
        needs_review_only=True
    )

    assert len(result) == 1


def test_no_matching_results(records):

    result = filter_applications(
        records,
        search="nonexistent applicant"
    )

    assert result == []


def test_missing_review_files(tmp_path):

    with pytest.raises(FileNotFoundError):

        load_review_data(
            tmp_path / "data",
            tmp_path / "output"
        )


def test_duplicate_drafts_rejected(tmp_path):

    draft = {
        "application_id": "APP-001",
        "tags": ["software"],
        "summary": "Applicant writes software.",
        "suggested_areas": [],
        "evidence": [],
        "questions_for_staff": [],
        "needs_review": False,
        "review_reasons": [],
        "drafted_by": "offline",
        "model": ""
    }

    path = tmp_path / "drafts.jsonl"

    line = json.dumps(draft) + "\n"

    path.write_text(
        line + line,
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_drafts(path)


def test_review_data_integration(tmp_path):

    output_dir = tmp_path / "output"

    run_pipeline(
        "data",
        output_dir,
        offline=True
    )

    records = load_review_data(
        "data",
        output_dir
    )

    assert len(records) > 0

    ids = [
        record["application_id"]
        for record in records
    ]

    assert len(ids) == len(set(ids))

    for record in records:

        app_id = record["application_id"]

        assert record["draft"]["application_id"] == app_id

        assert record["application"]["application_id"] == app_id

        assert all(
            row["application_id"] == app_id
            for row in record["rule_results"]
        )


def test_mismatched_draft_ids(tmp_path):

    output_dir = tmp_path / "output"

    run_pipeline(
        "data",
        output_dir,
        offline=True
    )

    path = output_dir / "drafts.jsonl"

    lines = path.read_text(
        encoding="utf-8"
    ).splitlines()

    path.write_text(
        "\n".join(lines[1:]) + "\n",
        encoding="utf-8"
    )

    with pytest.raises(
        ValueError,
        match="Draft IDs do not match"
    ):

        load_review_data(
            "data",
            output_dir
        )
