
import json

from src.validation import (
    validate_application,
    load_applications,
    write_rejected_csv
)


def make_application():
    """Create a valid application for testing."""

    return {
        "application_id": "TEST-001",
        "submitted_at": "2026-11-20T10:00:00+05:30",
        "applicant": {
            "name": "Test Applicant",
            "email": "test@example.com",
            "phone": None
        },
        "requested_areas": ["WOOD"]
    }


def test_valid_application():
    application = make_application()

    assert validate_application(application) == []


def test_missing_application_id():
    application = make_application()
    del application["application_id"]

    assert "Missing or invalid application_id" in (
        validate_application(application)
    )


def test_missing_applicant_name():
    application = make_application()
    application["applicant"]["name"] = ""

    assert "Missing applicant name" in (
        validate_application(application)
    )


def test_missing_contact_information():
    application = make_application()
    application["applicant"]["email"] = None
    application["applicant"]["phone"] = None

    assert "Missing applicant contact information" in (
        validate_application(application)
    )


def test_phone_only_application():
    application = make_application()
    application["applicant"]["email"] = None
    application["applicant"]["phone"] = "1234567890"

    assert validate_application(application) == []


def test_missing_requested_areas():
    application = make_application()
    application["requested_areas"] = []

    assert "Missing or invalid requested areas" in (
        validate_application(application)
    )


def test_unknown_area_preserved():
    application = make_application()
    application["requested_areas"] = ["UNKNOWN"]

    assert validate_application(application) == []


def test_invalid_timestamp():
    application = make_application()
    application["submitted_at"] = "invalid-date"

    assert "Invalid submission timestamp" in (
        validate_application(application)
    )


def test_timestamp_without_timezone():
    application = make_application()
    application["submitted_at"] = "2026-11-20T10:00:00"

    assert "Submission timestamp has no timezone offset" in (
        validate_application(application)
    )


def test_non_object_application():
    assert validate_application(["invalid"]) == [
        "Application must be a JSON object"
    ]


def test_whitespace_name():
    application = make_application()
    application["applicant"]["name"] = "   "

    assert "Missing applicant name" in (
        validate_application(application)
    )


def test_malformed_json_does_not_stop_pipeline(tmp_path):
    input_file = tmp_path / "applications.jsonl"

    application = make_application()

    input_file.write_text(
        json.dumps(application) + "\n"
        + "{invalid json}\n"
        + json.dumps(application) + "\n",
        encoding="utf-8"
    )

    valid, rejected = load_applications(input_file)

    assert len(valid) == 2
    assert len(rejected) == 1
    assert rejected[0]["line_number"] == 2


def test_invalid_encoding_does_not_stop_pipeline(tmp_path):
    input_file = tmp_path / "applications.jsonl"

    input_file.write_bytes(
        b"\xff\n"
        + json.dumps(make_application()).encode("utf-8")
        + b"\n"
    )

    valid, rejected = load_applications(input_file)

    assert len(valid) == 1
    assert len(rejected) == 1
    assert rejected[0]["line_number"] == 1


def test_rejected_csv_creation(tmp_path):
    output_file = tmp_path / "output" / "rejected.csv"

    rejected = [{
        "line_number": 2,
        "application_id": "TEST-002",
        "reason": "Missing applicant name"
    }]

    write_rejected_csv(rejected, output_file)

    assert output_file.exists()

    content = output_file.read_text(encoding="utf-8")

    assert "line_number,application_id,reason" in content
    assert "TEST-002" in content


def test_empty_rejected_csv(tmp_path):
    output_file = tmp_path / "rejected.csv"

    write_rejected_csv([], output_file)

    assert output_file.read_text().strip() == (
        "line_number,application_id,reason"
    )
