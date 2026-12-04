
import csv
import json
from datetime import datetime
from pathlib import Path


def is_non_empty_string(value):
    """Check whether a value is a non-empty string."""
    return isinstance(value, str) and bool(value.strip())


def validate_application(application):
    """Return validation errors for an application."""

    if not isinstance(application, dict):
        return ["Application must be a JSON object"]

    errors = []

    # Validate application ID
    if not is_non_empty_string(application.get("application_id")):
        errors.append("Missing or invalid application_id")

    # Validate applicant information
    applicant = application.get("applicant")

    if not isinstance(applicant, dict):
        errors.append("Missing or invalid applicant information")
    else:
        if not is_non_empty_string(applicant.get("name")):
            errors.append("Missing applicant name")

        email = applicant.get("email")
        phone = applicant.get("phone")

        if not (
            is_non_empty_string(email)
            or is_non_empty_string(phone)
        ):
            errors.append("Missing applicant contact information")

    # Validate requested areas
    requested_areas = application.get("requested_areas")

    if not isinstance(requested_areas, list) or not requested_areas:
        errors.append("Missing or invalid requested areas")

    elif not all(
        is_non_empty_string(area) for area in requested_areas
    ):
        errors.append("Requested areas must contain valid strings")

    # Validate submission timestamp
    submitted_at = application.get("submitted_at")

    if not is_non_empty_string(submitted_at):
        errors.append("Missing submission timestamp")
    else:
        try:
            timestamp = datetime.fromisoformat(submitted_at)

            if timestamp.utcoffset() is None:
                errors.append(
                    "Submission timestamp has no timezone offset"
                )

        except ValueError:
            errors.append("Invalid submission timestamp")

    return errors


def load_applications(file_path):
    """Read JSONL applications and separate unusable records."""

    valid_applications = []
    rejected_applications = []

    with Path(file_path).open("rb") as file:

        for line_number, raw_line in enumerate(file, start=1):

            try:
                line = raw_line.decode("utf-8")
                application = json.loads(line)

            except UnicodeDecodeError:
                rejected_applications.append({
                    "line_number": line_number,
                    "application_id": "",
                    "reason": "Invalid UTF-8 encoding"
                })
                continue

            except json.JSONDecodeError as error:
                rejected_applications.append({
                    "line_number": line_number,
                    "application_id": "",
                    "reason": f"Invalid JSON: {error.msg}"
                })
                continue

            errors = validate_application(application)

            if errors:
                application_id = ""

                if isinstance(application, dict):
                    value = application.get("application_id")

                    if isinstance(value, str):
                        application_id = value

                rejected_applications.append({
                    "line_number": line_number,
                    "application_id": application_id,
                    "reason": "; ".join(errors)
                })

            else:
                valid_applications.append(application)

    return valid_applications, rejected_applications


def write_rejected_csv(rejected_applications, output_path):
    """Write rejected records to a CSV file."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "line_number",
        "application_id",
        "reason"
    ]

    with output_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rejected_applications)
