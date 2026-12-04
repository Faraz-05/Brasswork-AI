
from datetime import date

import pytest

from src.rules import (
    calculate_age,
    check_age,
    check_induction,
    check_availability,
    check_application,
    load_area_rules,
    write_rule_checks_csv
)


@pytest.fixture
def config():
    return load_area_rules("data/areas.json")


@pytest.fixture
def wood(config):
    return next(
        area for area in config["areas"]
        if area["area_id"] == "WOOD"
    )


@pytest.fixture
def application():
    return {
        "application_id": "TEST-001",
        "applicant": {
            "name": "Test Applicant",
            "date_of_birth": "2000-01-01"
        },
        "guardian": None,
        "requested_areas": ["WOOD"],
        "inductions": [{
            "induction": "IND-WOOD",
            "completed_on": "2026-06-01"
        }],
        "availability": {
            "timezone": "Asia/Kolkata",
            "windows": [{
                "day": "Sat",
                "from": "10:00",
                "to": "12:00"
            }]
        }
    }


AS_OF = date(2026, 12, 1)


def test_age_before_birthday():
    assert calculate_age(
        date(2010, 12, 15), AS_OF
    ) == 15


def test_age_on_birthday():
    assert calculate_age(
        date(2010, 12, 1), AS_OF
    ) == 16


def test_adult_age(application, wood):
    assert check_age(application, wood, AS_OF)[0] == "pass"


def test_underage(application, wood):
    application["applicant"]["date_of_birth"] = "2012-01-01"

    assert check_age(application, wood, AS_OF)[0] == "fail"


def test_guardian_missing(application, wood):
    application["applicant"]["date_of_birth"] = "2010-01-01"

    assert check_age(application, wood, AS_OF)[0] == "fail"


def test_named_guardian(application, wood):
    application["applicant"]["date_of_birth"] = "2010-01-01"
    application["guardian"] = {"name": "Test Guardian"}

    assert check_age(application, wood, AS_OF)[0] == "pass"


def test_missing_dob(application, wood):
    application["applicant"]["date_of_birth"] = None

    assert check_age(application, wood, AS_OF)[0] == "unclear"


def test_conflicting_stated_age(application, wood):
    application["applicant"]["stated_age"] = 19

    assert check_age(application, wood, AS_OF)[0] == "unclear"


def test_valid_induction(application, wood):
    assert check_induction(
        application, wood, AS_OF
    )[0] == "pass"


def test_expired_induction(application, wood):
    application["inductions"][0]["completed_on"] = "2025-11-30"

    assert check_induction(
        application, wood, AS_OF
    )[0] == "fail"


def test_induction_expiry_boundary(application, wood):
    application["inductions"][0]["completed_on"] = "2025-12-01"

    assert check_induction(
        application, wood, AS_OF
    )[0] == "fail"


def test_missing_induction(application, wood):
    application["inductions"] = []

    assert check_induction(
        application, wood, AS_OF
    )[0] == "fail"


def test_future_induction(application, wood):
    application["inductions"][0]["completed_on"] = "2027-01-01"

    assert check_induction(
        application, wood, AS_OF
    )[0] == "unclear"


def test_valid_availability(application, wood, config):
    assert check_availability(
        application, wood, config
    )[0] == "pass"


def test_exactly_60_minutes(application, wood, config):
    application["availability"]["windows"] = [{
        "day": "Sat",
        "from": "09:00",
        "to": "11:00"
    }]

    assert check_availability(
        application, wood, config
    )[0] == "pass"


def test_59_minutes(application, wood, config):
    application["availability"]["windows"] = [{
        "day": "Sat",
        "from": "09:00",
        "to": "10:59"
    }]

    assert check_availability(
        application, wood, config
    )[0] == "fail"


def test_no_overlap(application, wood, config):
    application["availability"]["windows"] = [{
        "day": "Mon",
        "from": "10:00",
        "to": "12:00"
    }]

    assert check_availability(
        application, wood, config
    )[0] == "fail"


def test_london_timezone(application, wood, config):
    application["availability"] = {
        "timezone": "Europe/London",
        "windows": [{
            "day": "Sat",
            "from": "05:00",
            "to": "07:00"
        }]
    }

    assert check_availability(
        application, wood, config
    )[0] == "pass"


def test_missing_timezone(application, wood, config):
    application["availability"]["timezone"] = None

    assert check_availability(
        application, wood, config
    )[0] == "unclear"


def test_invalid_timezone(application, wood, config):
    application["availability"]["timezone"] = "Invalid/Zone"

    assert check_availability(
        application, wood, config
    )[0] == "unclear"


def test_invalid_window(application, wood, config):
    application["availability"]["windows"] = [{
        "day": "Sat",
        "from": "invalid",
        "to": "12:00"
    }]

    assert check_availability(
        application, wood, config
    )[0] == "unclear"


def test_cross_midnight(application, wood, config):
    application["availability"] = {
        "timezone": "Asia/Kolkata",
        "windows": [{
            "day": "Sat",
            "from": "15:00",
            "to": "01:00"
        }]
    }

    assert check_availability(
        application, wood, config
    )[0] == "pass"


def test_closed_area(application, config):
    application["requested_areas"] = ["LASER"]

    results = check_application(application, config)

    assert len(results) == 1
    assert results[0]["check"] == "area_open"
    assert results[0]["result"] == "fail"


def test_unknown_area(application, config):
    application["requested_areas"] = ["UNKNOWN"]

    results = check_application(application, config)

    assert len(results) == 1
    assert results[0]["result"] == "unclear"


def test_open_area_four_checks(application, config):
    results = check_application(application, config)

    assert len(results) == 4

    assert {row["check"] for row in results} == {
        "area_open",
        "age",
        "induction",
        "availability"
    }


def test_multiple_areas(application, config):
    application["requested_areas"] = [
        "WOOD", "ELEC", "LASER"
    ]

    results = check_application(application, config)

    assert len(results) == 9


def test_csv_creation(application, config, tmp_path):
    results = check_application(application, config)

    output = tmp_path / "rule_checks.csv"

    write_rule_checks_csv(results, output)

    assert output.exists()

    assert output.read_text().splitlines()[0] == (
        "application_id,area_id,check,result,detail"
    )
