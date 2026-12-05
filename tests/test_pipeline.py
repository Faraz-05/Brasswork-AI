
import csv
import hashlib
import json
import socket
from pathlib import Path

import pytest

from pipeline import run_pipeline
from src.schemas import Draft

def test_offline_pipeline(tmp_path, monkeypatch):

    def block_network(*args, **kwargs):
        raise AssertionError(
            "Offline mode attempted a network connection"
        )

    monkeypatch.setattr(
        socket.socket, "connect", block_network
    )

    monkeypatch.setattr(
        socket.socket, "connect_ex", block_network
    )

    monkeypatch.setattr(
        socket, "getaddrinfo", block_network
    )

    monkeypatch.delenv(
        "LLM_API_KEY", raising=False
    )

    monkeypatch.delenv(
        "LLM_BASE_URL", raising=False
    )

    monkeypatch.delenv(
        "LLM_MODEL", raising=False
    )

    stats = run_pipeline(
        "data",
        tmp_path,
        offline=True
    )

    expected_files = [
        "rejected.csv",
        "superseded.csv",
        "rule_checks.csv",
        "drafts.jsonl"
    ]

    for filename in expected_files:
        assert (tmp_path / filename).exists()

    assert stats["current"] == stats["drafts"]

    assert stats["total"] == (
        stats["rejected"]
        + stats["superseded"]
        + stats["duplicate_ids"]
        + stats["current"]
    )

def test_all_drafts_match_schema(tmp_path):

    run_pipeline(
        "data",
        tmp_path,
        offline=True
    )

    lines = (
        tmp_path / "drafts.jsonl"
    ).read_text(encoding="utf-8").splitlines()

    ids = []

    for line in lines:

        draft = Draft.model_validate_json(line)

        assert draft.drafted_by == "offline"

        ids.append(draft.application_id)

    assert len(ids) == len(set(ids))

def test_input_files_unchanged(tmp_path):

    paths = [
        path for path in Path("data").iterdir()
        if path.is_file()
    ]

    before = {
        path: hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in paths
    }

    run_pipeline(
        "data",
        tmp_path,
        offline=True
    )

    after = {
        path: hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in paths
    }

    assert before == after

def test_output_consistency(tmp_path):

    run_pipeline(
        "data",
        tmp_path,
        offline=True
    )

    drafts = [
        json.loads(line)
        for line in (
            tmp_path / "drafts.jsonl"
        ).read_text(encoding="utf-8").splitlines()
    ]

    with (
        tmp_path / "rule_checks.csv"
    ).open(encoding="utf-8") as file:

        rule_rows = list(csv.DictReader(file))

    draft_ids = {
        draft["application_id"]
        for draft in drafts
    }

    rule_ids = {
        row["application_id"]
        for row in rule_rows
    }

    assert draft_ids == rule_ids

def test_missing_input_folder(tmp_path):

    with pytest.raises(FileNotFoundError):

        run_pipeline(
            tmp_path / "missing",
            tmp_path / "output",
            offline=True
        )

def test_output_cannot_overwrite_input():

    with pytest.raises(ValueError):

        run_pipeline(
            "data",
            "data",
            offline=True
        )