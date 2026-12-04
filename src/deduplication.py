
import csv
from datetime import date, datetime
from pathlib import Path


def normalize_text(value):
    """Normalize text for case-insensitive comparison."""

    if not isinstance(value, str):
        return ""

    return " ".join(value.casefold().split())


def normalize_phone(value):
    """Remove spaces, hyphens and other phone formatting."""

    if not isinstance(value, str):
        return ""

    return "".join(char for char in value if char.isdigit())


def normalize_dob(value):
    """Return a valid date of birth or an empty string."""

    if not isinstance(value, str):
        return ""

    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return ""


def same_person(first, second):
    """Determine whether two applications likely belong
    to the same person.
    """

    a = first["applicant"]
    b = second["applicant"]

    name_a = normalize_text(a.get("name"))
    name_b = normalize_text(b.get("name"))

    # Shared contact information alone is insufficient.
    if not name_a or name_a != name_b:
        return False

    dob_a = normalize_dob(a.get("date_of_birth"))
    dob_b = normalize_dob(b.get("date_of_birth"))

    # Conflicting dates of birth prevent a match.
    if dob_a and dob_b:
        return dob_a == dob_b

    email_a = normalize_text(a.get("email"))
    email_b = normalize_text(b.get("email"))

    phone_a = normalize_phone(a.get("phone"))
    phone_b = normalize_phone(b.get("phone"))

    email_match = bool(email_a and email_a == email_b)
    phone_match = bool(phone_a and phone_a == phone_b)

    return email_match or phone_match


def deduplicate_applications(applications):
    """Keep the latest submission for each identified person."""

    current = []
    superseded = []
    seen_ids = set()

    # Newest submissions are processed first.
    ordered = sorted(
        applications,
        key=lambda app: datetime.fromisoformat(
            app["submitted_at"]
        ),
        reverse=True
    )

    for application in ordered:

        application_id = application["application_id"]

        # Repeated IDs represent duplicate records.
        if application_id in seen_ids:
            continue

        seen_ids.add(application_id)

        replacement = None

        for existing in current:
            if same_person(application, existing):
                replacement = existing
                break

        if replacement is not None:

            superseded.append({
                "application_id": application_id,
                "replaced_by": replacement["application_id"]
            })

        else:
            current.append(application)

    return current, superseded


def write_superseded_csv(superseded, output_path):
    """Write superseded submissions to a CSV file."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["application_id", "replaced_by"]
        )

        writer.writeheader()
        writer.writerows(superseded)
