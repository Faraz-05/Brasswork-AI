
import json

import pytest

from src.evaluation import (
    load_labelled_samples,
    prepare_application,
    safe_divide,
    calculate_f1,
    calculate_percentile,
    calculate_tag_metrics,
    calculate_review_metrics,
    calculate_latency_metrics,
    identify_failures,
    calculate_consistency,
    summarize_results
)

from evaluate import (
    evaluate_run,
    run_evaluation
)


@pytest.fixture
def sample():

    return {
        "sample_id": "S01",
        "experience": "I write Python code.",
        "project_idea": "Build software.",
        "expected_tags": ["software"],
        "expected_needs_review": False
    }


@pytest.fixture
def prediction():

    return {
        "sample_id": "S01",
        "expected_tags": [
            "electronics",
            "software"
        ],
        "predicted_tags": [
            "electronics",
            "repair"
        ],
        "expected_needs_review": True,
        "predicted_needs_review": False,
        "latency_seconds": 1.0,
        "drafted_by": "llm",
        "model": "test-model"
    }


def test_load_labelled_sample(tmp_path, sample):

    path = tmp_path / "labelled.jsonl"

    path.write_text(
        json.dumps(sample) + "\n",
        encoding="utf-8"
    )

    loaded = load_labelled_samples(path)

    assert loaded == [sample]


def test_empty_sample_file(tmp_path):

    path = tmp_path / "labelled.jsonl"

    path.write_text(
        "",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_labelled_samples(path)


def test_duplicate_sample_ids(tmp_path, sample):

    path = tmp_path / "labelled.jsonl"

    line = json.dumps(sample) + "\n"

    path.write_text(
        line + line,
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_labelled_samples(path)


def test_invalid_expected_tag(tmp_path, sample):

    sample["expected_tags"] = ["invalid_tag"]

    path = tmp_path / "labelled.jsonl"

    path.write_text(
        json.dumps(sample),
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_labelled_samples(path)


def test_invalid_review_flag(tmp_path, sample):

    sample["expected_needs_review"] = "false"

    path = tmp_path / "labelled.jsonl"

    path.write_text(
        json.dumps(sample),
        encoding="utf-8"
    )

    with pytest.raises(ValueError):

        load_labelled_samples(path)


def test_no_label_leakage(sample):

    application = prepare_application(sample)

    assert "expected_tags" not in application

    assert "expected_needs_review" not in application

    assert application["experience"] == (
        sample["experience"]
    )

    assert application["application_id"] == "S01"


def test_safe_division():

    assert safe_divide(5, 10) == 0.5

    assert safe_divide(5, 0) == 0.0


def test_f1_calculation():

    assert calculate_f1(0.5, 0.5) == 0.5

    assert calculate_f1(0, 0) == 0.0


def test_percentile():

    values = [1, 2, 3, 4, 5]

    assert calculate_percentile(
        values, 50
    ) == 3

    assert calculate_percentile(
        values, 95
    ) == pytest.approx(4.8)


def test_tag_metrics(prediction):

    metrics = calculate_tag_metrics(
        [prediction]
    )

    assert metrics["true_positives"] == 1

    assert metrics["false_positives"] == 1

    assert metrics["false_negatives"] == 1

    assert metrics["precision"] == 0.5

    assert metrics["recall"] == 0.5

    assert metrics["f1"] == 0.5

    assert metrics["exact_match"] == 0.0


def test_perfect_tag_match(prediction):

    prediction["predicted_tags"] = (
        prediction["expected_tags"]
    )

    metrics = calculate_tag_metrics(
        [prediction]
    )

    assert metrics["f1"] == 1.0

    assert metrics["exact_match"] == 1.0


def test_tag_order_does_not_matter(prediction):

    prediction["predicted_tags"] = [
        "software",
        "electronics"
    ]

    metrics = calculate_tag_metrics(
        [prediction]
    )

    assert metrics["exact_match"] == 1.0


def test_empty_tag_sets(prediction):

    prediction["expected_tags"] = []

    prediction["predicted_tags"] = []

    metrics = calculate_tag_metrics(
        [prediction]
    )

    assert metrics["exact_match"] == 1.0

    assert metrics["false_positives"] == 0

    assert metrics["false_negatives"] == 0


def test_review_false_negative(prediction):

    metrics = calculate_review_metrics(
        [prediction]
    )

    assert metrics["false_negatives"] == 1

    assert metrics["accuracy"] == 0.0

    assert metrics["recall"] == 0.0


def test_review_true_positive(prediction):

    prediction["predicted_needs_review"] = True

    metrics = calculate_review_metrics(
        [prediction]
    )

    assert metrics["true_positives"] == 1

    assert metrics["accuracy"] == 1.0

    assert metrics["recall"] == 1.0


def test_review_false_positive(prediction):

    prediction["expected_needs_review"] = False

    prediction["predicted_needs_review"] = True

    metrics = calculate_review_metrics(
        [prediction]
    )

    assert metrics["false_positives"] == 1


def test_review_true_negative(prediction):

    prediction["expected_needs_review"] = False

    prediction["predicted_needs_review"] = False

    metrics = calculate_review_metrics(
        [prediction]
    )

    assert metrics["true_negatives"] == 1

    assert metrics["accuracy"] == 1.0


def test_latency_metrics(prediction):

    second = dict(prediction)

    second["latency_seconds"] = 3.0

    metrics = calculate_latency_metrics([
        prediction,
        second
    ])

    assert metrics["mean"] == 2.0

    assert metrics["median"] == 2.0

    assert metrics["min"] == 1.0

    assert metrics["max"] == 3.0

    assert metrics["total"] == 4.0


def test_failure_identification(prediction):

    failures = identify_failures(
        [prediction]
    )

    assert len(failures) == 1

    assert failures[0]["missing_tags"] == [
        "software"
    ]

    assert failures[0]["extra_tags"] == [
        "repair"
    ]

    assert failures[0]["review_mismatch"] is True


def test_perfect_prediction_has_no_failure(prediction):

    prediction["predicted_tags"] = (
        prediction["expected_tags"]
    )

    prediction["predicted_needs_review"] = (
        prediction["expected_needs_review"]
    )

    assert identify_failures(
        [prediction]
    ) == []


def test_perfect_consistency(prediction):

    metrics = calculate_consistency([
        [prediction],
        [dict(prediction)]
    ])

    assert metrics["tag_consistency"] == 1.0

    assert metrics["flag_consistency"] == 1.0

    assert metrics["combined_consistency"] == 1.0


def test_changed_predictions(prediction):

    second = dict(prediction)

    second["predicted_tags"] = ["software"]

    second["predicted_needs_review"] = True

    metrics = calculate_consistency([
        [prediction],
        [second]
    ])

    assert metrics["tag_consistency"] == 0.0

    assert metrics["flag_consistency"] == 0.0

    assert metrics["changed_samples"] == ["S01"]


def test_consistency_requires_multiple_runs(prediction):

    with pytest.raises(ValueError):

        calculate_consistency([
            [prediction]
        ])


def test_consistency_requires_matching_ids(prediction):

    second = dict(prediction)

    second["sample_id"] = "S02"

    with pytest.raises(ValueError):

        calculate_consistency([
            [prediction],
            [second]
        ])


def test_fallback_rate(prediction):

    fallback = dict(prediction)

    fallback["drafted_by"] = "offline_fallback"

    summary = summarize_results([
        prediction,
        fallback
    ])

    assert summary["fallback_rate"] == 0.5

    assert summary["sources"]["llm"] == 1

    assert summary["sources"]["offline_fallback"] == 1


def test_offline_evaluation_integration(tmp_path):

    evaluation = run_evaluation(
        input_dir="data",
        output_dir=tmp_path / "output",
        mode="offline",
        runs=2
    )

    result = evaluation["modes"]["offline"]

    assert result["sample_count"] > 0

    assert result["total_generations"] == (
        result["sample_count"] * 2
    )

    assert result["consistency"][
        "combined_consistency"
    ] == 1.0

    assert result["overall"][
        "fallback_rate"
    ] == 0.0

    assert (
        tmp_path / "output" / "eval.md"
    ).exists()

    assert (
        tmp_path / "output" / "eval_results.json"
    ).exists()


def test_evaluation_requires_two_runs(tmp_path):

    with pytest.raises(ValueError):

        run_evaluation(
            input_dir="data",
            output_dir=tmp_path,
            mode="offline",
            runs=1
        )


def test_invalid_evaluation_mode(tmp_path):

    with pytest.raises(ValueError):

        run_evaluation(
            input_dir="data",
            output_dir=tmp_path,
            mode="invalid",
            runs=2
        )


def test_evaluation_does_not_modify_inputs(tmp_path):

    from pathlib import Path

    source = Path(
        "data/labelled_sample.jsonl"
    )

    before = source.read_bytes()

    run_evaluation(
        input_dir="data",
        output_dir=tmp_path / "output",
        mode="offline",
        runs=2
    )

    assert source.read_bytes() == before


def test_hosted_evaluation_no_label_leakage(sample):

    class FakeDrafter:

        def generate(
            self,
            application,
            rule_results,
            config
        ):

            assert "expected_tags" not in application

            assert (
                "expected_needs_review"
                not in application
            )

            assert rule_results == []

            return {
                "application_id": "S01",
                "tags": ["software"],
                "summary": "Applicant writes Python code.",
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

    results = evaluate_run(
        samples=[sample],
        config={},
        mode="hosted",
        run_number=1,
        drafter=FakeDrafter()
    )

    assert len(results) == 1

    assert results[0]["drafted_by"] == "llm"

    assert results[0]["predicted_tags"] == [
        "software"
    ]
