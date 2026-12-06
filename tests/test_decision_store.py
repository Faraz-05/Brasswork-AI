
import csv

import pytest

from src.decision_store import DecisionStore


@pytest.fixture
def store(tmp_path):

    return DecisionStore(
        tmp_path / "review.db"
    )


def test_database_created(store):

    assert store.db_path.exists()


def test_initial_decisions_empty(store):

    assert store.get_all_latest_decisions() == []


def test_record_decision(store):

    decision_id = store.record_decision(
        "APP-001",
        "book_induction",
        "Requirements reviewed",
        "Reviewer One"
    )

    assert decision_id > 0


def test_latest_decision(store):

    store.record_decision(
        "APP-001",
        "book_induction",
        "Requirements reviewed",
        "Reviewer One"
    )

    decision = store.get_latest_decision(
        "APP-001"
    )

    assert decision["decision"] == "book_induction"

    assert decision["reviewer"] == "Reviewer One"


def test_unknown_application(store):

    assert store.get_latest_decision(
        "UNKNOWN"
    ) is None


def test_invalid_decision(store):

    with pytest.raises(ValueError):

        store.record_decision(
            "APP-001",
            "automatic_approval",
            "Invalid decision",
            "Reviewer One"
        )


def test_missing_reason(store):

    with pytest.raises(ValueError):

        store.record_decision(
            "APP-001",
            "decline",
            " ",
            "Reviewer One"
        )


def test_missing_reviewer(store):

    with pytest.raises(ValueError):

        store.record_decision(
            "APP-001",
            "decline",
            "Missing requirements",
            ""
        )


def test_missing_application_id(store):

    with pytest.raises(ValueError):

        store.record_decision(
            "",
            "decline",
            "Missing requirements",
            "Reviewer One"
        )


def test_decision_history_preserved(store):

    store.record_decision(
        "APP-001",
        "ask_more_information",
        "Need clarification",
        "Reviewer One"
    )

    store.record_decision(
        "APP-001",
        "book_induction",
        "Clarification received",
        "Reviewer Two"
    )

    history = store.get_decision_history(
        "APP-001"
    )

    assert len(history) == 2

    assert history[0]["decision"] == (
        "book_induction"
    )

    assert history[1]["decision"] == (
        "ask_more_information"
    )


def test_latest_decisions_unique(store):

    store.record_decision(
        "APP-001",
        "ask_more_information",
        "Need clarification",
        "Reviewer One"
    )

    store.record_decision(
        "APP-001",
        "book_induction",
        "Clarification received",
        "Reviewer One"
    )

    store.record_decision(
        "APP-002",
        "decline",
        "Requirements not met",
        "Reviewer Two"
    )

    decisions = store.get_all_latest_decisions()

    assert len(decisions) == 2


def test_database_persistence(store):

    store.record_decision(
        "APP-001",
        "book_induction",
        "Requirements reviewed",
        "Reviewer One"
    )

    reopened = DecisionStore(store.db_path)

    assert reopened.get_latest_decision(
        "APP-001"
    )["decision"] == "book_induction"


def test_csv_export(store, tmp_path):

    store.record_decision(
        "APP-001",
        "book_induction",
        "Requirements reviewed",
        "Reviewer One"
    )

    path = store.export_decisions(
        tmp_path / "decisions.csv"
    )

    with path.open(
        encoding="utf-8",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 1

    assert rows[0]["application_id"] == "APP-001"

    assert rows[0]["decision"] == "book_induction"


def test_csv_exports_latest_only(store, tmp_path):

    store.record_decision(
        "APP-001",
        "ask_more_information",
        "Need clarification",
        "Reviewer One"
    )

    store.record_decision(
        "APP-001",
        "book_induction",
        "Clarification received",
        "Reviewer One"
    )

    path = store.export_decisions(
        tmp_path / "decisions.csv"
    )

    with path.open(
        encoding="utf-8",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 1

    assert rows[0]["decision"] == "book_induction"


def test_empty_csv_export(store, tmp_path):

    path = store.export_decisions(
        tmp_path / "decisions.csv"
    )

    with path.open(
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        rows = list(reader)

    assert rows == []

    assert reader.fieldnames == [
        "application_id",
        "decision",
        "reason",
        "reviewer",
        "decided_at"
    ]


def test_sql_injection_stored_as_text(store):

    reason = "'; DROP TABLE decisions; --"

    store.record_decision(
        "APP-001",
        "decline",
        reason,
        "Reviewer One"
    )

    decision = store.get_latest_decision(
        "APP-001"
    )

    assert decision["reason"] == reason
