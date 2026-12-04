
import csv
import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


DAYS = {
    "Mon": 0,
    "Tue": 1,
    "Wed": 2,
    "Thu": 3,
    "Fri": 4,
    "Sat": 5,
    "Sun": 6
}


def load_area_rules(file_path):
    """Load the original makerspace configuration."""

    with Path(file_path).open(encoding="utf-8") as file:
        return json.load(file)


def parse_date(value):
    """Safely convert a string into a date."""

    if not isinstance(value, str):
        return None

    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def calculate_age(dob, as_of):
    """Calculate completed years of age."""

    return as_of.year - dob.year - (
        (as_of.month, as_of.day) < (dob.month, dob.day)
    )


def make_result(application_id, area_id, check, result, detail):
    """Create a standardized rule-check record."""

    return {
        "application_id": application_id,
        "area_id": area_id,
        "check": check,
        "result": result,
        "detail": detail
    }


def check_age(application, area, as_of):
    """Check minimum age and guardian requirements."""

    applicant = application["applicant"]

    dob = parse_date(applicant.get("date_of_birth"))
    stated_age = applicant.get("stated_age")

    if dob is None or dob > as_of:
        return "unclear", "Missing or invalid date of birth"

    age = calculate_age(dob, as_of)

    if stated_age is not None:
        if type(stated_age) is not int or stated_age != age:
            return "unclear", (
                f"Calculated age {age} conflicts with "
                f"stated age {stated_age}"
            )

    minimum_age = area["min_age"]
    guardian_below = area["guardian_below"]

    if age < minimum_age:
        return "fail", (
            f"Age {age} is below minimum age {minimum_age}"
        )

    if age < guardian_below:

        guardian = application.get("guardian")

        if not isinstance(guardian, dict):
            return "fail", "Required guardian is missing"

        guardian_name = guardian.get("name")

        if (
            not isinstance(guardian_name, str)
            or not guardian_name.strip()
        ):
            return "fail", "Required guardian name is missing"

        return "pass", (
            f"Age {age} meets requirements with named guardian"
        )

    return "pass", f"Age {age} meets area requirements"


def add_one_year(value):
    """Calculate the calendar anniversary of a date."""

    try:
        return value.replace(year=value.year + 1)

    except ValueError:
        # Handle February 29 in a non-leap year.
        return value.replace(
            year=value.year + 1,
            day=28
        )


def check_induction(application, area, as_of):
    """Check whether a valid induction is on record."""

    inductions = application.get("inductions")

    if not isinstance(inductions, list):
        return "unclear", "Missing or invalid induction records"

    required = area["induction"]
    invalid_record = False
    expired_record = False

    for record in inductions:

        if not isinstance(record, dict):
            invalid_record = True
            continue

        if record.get("induction") != required:
            continue

        completed = parse_date(record.get("completed_on"))

        if completed is None or completed > as_of:
            invalid_record = True
            continue

        expires = add_one_year(completed)

        if completed <= as_of < expires:
            return "pass", (
                f"{required} completed on {completed}; "
                f"expires on {expires}"
            )

        expired_record = True

    if invalid_record:
        return "unclear", "Invalid induction information"

    if expired_record:
        return "fail", f"{required} has expired"

    return "fail", f"No valid {required} induction on record"


def create_interval(day, start, end, tz, monday):
    """Convert a weekly time window into UTC datetimes."""

    if day not in DAYS:
        raise ValueError("Invalid weekday")

    current_date = monday + timedelta(days=DAYS[day])

    start_time = time.fromisoformat(start)
    end_time = time.fromisoformat(end)

    if start_time.tzinfo or end_time.tzinfo:
        raise ValueError("Expected local time without offset")

    if start_time == end_time:
        raise ValueError("Zero-duration time window")

    start_dt = datetime.combine(
        current_date, start_time, tzinfo=tz
    )

    end_dt = datetime.combine(
        current_date, end_time, tzinfo=tz
    )

    # Support availability extending past midnight.
    if end_dt < start_dt:
        end_dt += timedelta(days=1)

    return (
        start_dt.astimezone(timezone.utc),
        end_dt.astimezone(timezone.utc)
    )


def check_availability(application, area, config):
    """Check for at least 60 minutes of overlapping time."""

    availability = application.get("availability")

    if not isinstance(availability, dict):
        return "unclear", "Missing availability information"

    applicant_timezone = availability.get("timezone")
    windows = availability.get("windows")

    if not isinstance(applicant_timezone, str):
        return "unclear", "Missing applicant timezone"

    if not applicant_timezone.strip():
        return "unclear", "Missing applicant timezone"

    if not isinstance(windows, list) or not windows:
        return "unclear", "No structured availability windows"

    try:
        applicant_tz = ZoneInfo(applicant_timezone)
        area_tz = ZoneInfo(config["slot_timezone"])

    except (ZoneInfoNotFoundError, ValueError):
        return "unclear", "Invalid timezone information"

    as_of = date.fromisoformat(config["as_of"])

    # Use the reference date's calendar week.
    monday = as_of - timedelta(days=as_of.weekday())

    area_intervals = []

    # Adjacent weeks handle timezone and midnight boundaries.
    for week_offset in (-7, 0, 7):

        week_start = monday + timedelta(days=week_offset)

        for day, start, end in area["open_slots"]:

            area_intervals.append(
                create_interval(
                    day, start, end, area_tz, week_start
                )
            )

    max_overlap = 0
    invalid_window = False

    for window in windows:

        if not isinstance(window, dict):
            invalid_window = True
            continue

        try:
            applicant_start, applicant_end = create_interval(
                window["day"],
                window["from"],
                window["to"],
                applicant_tz,
                monday
            )

        except (KeyError, ValueError, TypeError):
            invalid_window = True
            continue

        for area_start, area_end in area_intervals:

            overlap_start = max(
                applicant_start, area_start
            )

            overlap_end = min(
                applicant_end, area_end
            )

            overlap_minutes = max(
                0,
                (overlap_end - overlap_start)
                .total_seconds() / 60
            )

            max_overlap = max(
                max_overlap, overlap_minutes
            )

    if max_overlap >= 60:
        return "pass", (
            f"Maximum availability overlap: "
            f"{max_overlap:g} minutes"
        )

    if invalid_window:
        return "unclear", (
            "One or more availability windows are invalid"
        )

    return "fail", (
        f"Maximum overlap: {max_overlap:g} minutes; "
        "at least 60 minutes required"
    )


def check_application(application, config):
    """Run deterministic checks for every requested area."""

    results = []

    application_id = application["application_id"]

    as_of = date.fromisoformat(config["as_of"])

    areas = {
        area["area_id"]: area
        for area in config["areas"]
    }

    for area_id in application["requested_areas"]:

        area = areas.get(area_id)

        if area is None:

            results.append(make_result(
                application_id,
                area_id,
                "area_open",
                "unclear",
                "Unknown requested area"
            ))

            continue

        if area["status"] != "open":

            results.append(make_result(
                application_id,
                area_id,
                "area_open",
                "fail",
                f"{area['name']} is not open"
            ))

            continue

        results.append(make_result(
            application_id,
            area_id,
            "area_open",
            "pass",
            f"{area['name']} is open"
        ))

        result, detail = check_age(
            application, area, as_of
        )

        results.append(make_result(
            application_id,
            area_id,
            "age",
            result,
            detail
        ))

        result, detail = check_induction(
            application, area, as_of
        )

        results.append(make_result(
            application_id,
            area_id,
            "induction",
            result,
            detail
        ))

        result, detail = check_availability(
            application, area, config
        )

        results.append(make_result(
            application_id,
            area_id,
            "availability",
            result,
            detail
        ))

    return results


def run_rule_checks(applications, config):
    """Run rule checks across all current applications."""

    results = []

    for application in applications:
        results.extend(
            check_application(application, config)
        )

    return results


def write_rule_checks_csv(results, output_path):
    """Write deterministic rule results to CSV."""

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with output_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "application_id",
                "area_id",
                "check",
                "result",
                "detail"
            ]
        )

        writer.writeheader()
        writer.writerows(results)
