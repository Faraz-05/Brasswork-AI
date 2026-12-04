
import csv

from src.deduplication import (
    normalize_text,
    normalize_phone,
    same_person,
    deduplicate_applications,
    write_superseded_csv
)


def make_application(
    app_id="APP-001",
    submitted_at="2026-11-10T10:00:00+05:30",
    name="Test Applicant",
    email="test@example.com",
    phone="9876543210",
    dob="2000-01-01"
):
    return {
        "application_id": app_id,
        "submitted_at": submitted_at,
        "applicant": {
            "name": name,
            "email": email,
            "phone": phone,
            "date_of_birth": dob
        },
        "requested_areas": ["WOOD"]
    }


def test_normalize_text():
    assert normalize_text("  TEST   Applicant ") == (
        "test applicant"
    )


def test_normalize_phone():
    assert normalize_phone("98765-43210") == "9876543210"


def test_same_name_and_dob():
    first = make_application()

    second = make_application(
        email="new@example.com",
        phone="1234567890"
    )

    assert same_person(first, second)


def test_same_email_different_people():
    first = make_application(name="Person One")
    second = make_application(name="Person Two")

    assert not same_person(first, second)


def test_conflicting_dob():
    first = make_application(dob="2000-01-01")
    second = make_application(dob="2001-01-01")

    assert not same_person(first, second)


def test_missing_dob_with_matching_email():
    first = make_application(dob=None)
    second = make_application(dob=None)

    assert same_person(first, second)


def test_missing_dob_with_matching_phone():
    first = make_application(
        dob=None,
        email=None,
        phone="98765-43210"
    )

    second = make_application(
        dob=None,
        email=None,
        phone="9876543210"
    )

    assert same_person(first, second)


def test_same_name_without_matching_identity():
    first = make_application(
        dob=None,
        email="first@example.com",
        phone="1111111111"
    )

    second = make_application(
        dob=None,
        email="second@example.com",
        phone="2222222222"
    )

    assert not same_person(first, second)


def test_latest_submission_kept():
    first = make_application()

    second = make_application(
        app_id="APP-002",
        submitted_at="2026-11-20T10:00:00+05:30"
    )

    current, superseded = deduplicate_applications(
        [first, second]
    )

    assert len(current) == 1
    assert current[0]["application_id"] == "APP-002"

    assert superseded == [{
        "application_id": "APP-001",
        "replaced_by": "APP-002"
    }]


def test_three_submissions():
    first = make_application(app_id="APP-001")

    second = make_application(
        app_id="APP-002",
        submitted_at="2026-11-20T10:00:00+05:30"
    )

    third = make_application(
        app_id="APP-003",
        submitted_at="2026-11-28T10:00:00+05:30"
    )

    current, superseded = deduplicate_applications(
        [second, first, third]
    )

    assert len(current) == 1
    assert len(superseded) == 2

    assert all(
        item["replaced_by"] == "APP-003"
        for item in superseded
    )


def test_duplicate_application_id():
    application = make_application()

    current, superseded = deduplicate_applications(
        [application, application]
    )

    assert len(current) == 1
    assert superseded == []


def test_family_email_preserved():
    first = make_application(
        app_id="APP-001",
        name="Person One"
    )

    second = make_application(
        app_id="APP-002",
        name="Person Two"
    )

    current, superseded = deduplicate_applications(
        [first, second]
    )

    assert len(current) == 2
    assert superseded == []


def test_timezone_aware_submission_order():
    first = make_application(
        app_id="APP-001",
        submitted_at="2026-11-20T15:00:00+05:30"
    )

    second = make_application(
        app_id="APP-002",
        submitted_at="2026-11-20T10:00:00+00:00"
    )

    current, superseded = deduplicate_applications(
        [first, second]
    )

    assert current[0]["application_id"] == "APP-002"


def test_empty_input():
    assert deduplicate_applications([]) == ([], [])


def test_superseded_csv(tmp_path):
    output = tmp_path / "superseded.csv"

    write_superseded_csv(
        [{
            "application_id": "APP-001",
            "replaced_by": "APP-002"
        }],
        output
    )

    with output.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert rows == [{
        "application_id": "APP-001",
        "replaced_by": "APP-002"
    }]
