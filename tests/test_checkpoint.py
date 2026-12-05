
import json

import pytest

from src.checkpoint import (
    create_input_fingerprint,
    load_existing_drafts,
    save_checkpoint,
    save_metadata,
    load_metadata
)


@pytest.fixture
def sample_draft():

    return {
        "application_id": "TEST-001",
        "tags": ["software"],
        "summary": "Applicant has programming experience.",
        "suggested_areas": [],
        "evidence": [
            {
                "field": "experience",
                "quote": "I write Python code."
            }
        ],
        "questions_for_staff": [],
        "needs_review": False,
        "review_reasons": [],
        "drafted_by": "llm",
        "model": "test-model"
    }


def test_missing_checkpoint(tmp_path):

    result = load_existing_drafts(
        tmp_path / "missing.jsonl"
    )

    assert result == {}


def test_checkpoint_creation(tmp_path, sample_draft):

    path = tmp_path / "checkpoint.jsonl"

    save_checkpoint(
        {"TEST-001": sample_draft},
        path
    )

    assert path.exists()


def test_checkpoint_round_trip(tmp_path, sample_draft):

    path = tmp_path / "checkpoint.jsonl"

    save_checkpoint(
        {"TEST-001": sample_draft},
        path
    )

    loaded = load_existing_drafts(path)

    assert loaded["TEST-001"] == sample_draft


def test_invalid_checkpoint_line(tmp_path):

    path = tmp_path / "checkpoint.jsonl"

    path.write_text(
        "invalid json\n",
        encoding="utf-8"
    )

    assert load_existing_drafts(path) == {}


def test_invalid_draft_schema(tmp_path):

    path = tmp_path / "checkpoint.jsonl"

    path.write_text(
        json.dumps({
            "application_id": "TEST-001"
        }),
        encoding="utf-8"
    )

    assert load_existing_drafts(path) == {}


def test_checkpoint_replacement(tmp_path, sample_draft):

    path = tmp_path / "checkpoint.jsonl"

    save_checkpoint(
        {"TEST-001": sample_draft},
        path
    )

    updated = dict(sample_draft)

    updated["summary"] = "Updated summary."

    save_checkpoint(
        {"TEST-001": updated},
        path
    )

    loaded = load_existing_drafts(path)

    assert loaded["TEST-001"]["summary"] == (
        "Updated summary."
    )


def test_metadata_round_trip(tmp_path):

    path = tmp_path / "metadata.json"

    metadata = {
        "input_fingerprint": "test-hash",
        "model": "test-model"
    }

    save_metadata(path, metadata)

    assert load_metadata(path) == metadata


def test_missing_metadata(tmp_path):

    assert load_metadata(
        tmp_path / "missing.json"
    ) is None


def test_fingerprint_is_deterministic(tmp_path):

    (tmp_path / "applications.jsonl").write_text(
        "{}",
        encoding="utf-8"
    )

    (tmp_path / "areas.json").write_text(
        "{}",
        encoding="utf-8"
    )

    first = create_input_fingerprint(tmp_path)

    second = create_input_fingerprint(tmp_path)

    assert first == second


def test_fingerprint_detects_input_changes(tmp_path):

    applications = tmp_path / "applications.jsonl"

    applications.write_text(
        "{}",
        encoding="utf-8"
    )

    (tmp_path / "areas.json").write_text(
        "{}",
        encoding="utf-8"
    )

    first = create_input_fingerprint(tmp_path)

    applications.write_text(
        '{"changed": true}',
        encoding="utf-8"
    )

    second = create_input_fingerprint(tmp_path)

    assert first != second


def test_temporary_file_removed(tmp_path, sample_draft):

    path = tmp_path / "checkpoint.jsonl"

    save_checkpoint(
        {"TEST-001": sample_draft},
        path
    )

    assert not (
        tmp_path / "checkpoint.jsonl.tmp"
    ).exists()
