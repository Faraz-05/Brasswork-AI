
import json
import math

from pathlib import Path
from statistics import mean
from collections import Counter

ALLOWED_TAGS = {
    "woodworking",
    "electronics",
    "3d_printing",
    "laser_cutting",
    "textiles",
    "metalwork",
    "software",
    "repair"
}

def load_labelled_samples(file_path):
    """Load and validate the staff-labelled dataset."""

    samples = []
    seen_ids = set()

    with Path(file_path).open(
        encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(
            file, start=1
        ):

            if not line.strip():
                continue

            sample = json.loads(line)

            required_fields = {
                "sample_id",
                "experience",
                "project_idea",
                "expected_tags",
                "expected_needs_review"
            }

            if (
                not isinstance(sample, dict)
                or not required_fields.issubset(sample)
            ):
                raise ValueError(
                    f"Invalid sample at line {line_number}"
                )

            sample_id = sample["sample_id"]

            if (
                not isinstance(sample_id, str)
                or not sample_id.strip()
            ):
                raise ValueError("Invalid sample ID")

            if sample_id in seen_ids:
                raise ValueError(
                    f"Duplicate sample ID: {sample_id}"
                )

            for field in ["experience", "project_idea"]:

                if not isinstance(sample[field], str):
                    raise ValueError(
                        f"Invalid {field} for {sample_id}"
                    )

            tags = sample["expected_tags"]

            if (
                not isinstance(tags, list)
                or not all(
                    isinstance(tag, str)
                    and tag in ALLOWED_TAGS
                    for tag in tags
                )
            ):
                raise ValueError(
                    f"Invalid expected tags for {sample_id}"
                )

            if not isinstance(
                sample["expected_needs_review"], bool
            ):
                raise ValueError(
                    f"Invalid review flag for {sample_id}"
                )

            seen_ids.add(sample_id)
            samples.append(sample)

    if not samples:
        raise ValueError("Labelled sample is empty")

    return samples

def prepare_application(sample):
    """Create model input without exposing expected labels."""

    return {
        "application_id": sample["sample_id"],
        "experience": sample["experience"],
        "project_idea": sample["project_idea"],
        "requested_areas": []
    }

def safe_divide(numerator, denominator):
    """Avoid division-by-zero errors."""

    if denominator == 0:
        return 0.0

    return numerator / denominator

def calculate_f1(precision, recall):
    """Calculate the harmonic mean."""

    return safe_divide(
        2 * precision * recall,
        precision + recall
    )

def calculate_percentile(values, percentile):
    """Calculate percentile using linear interpolation."""

    if not values:
        return 0.0

    ordered = sorted(values)

    position = (
        (len(ordered) - 1)
        * percentile / 100
    )

    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return ordered[lower]

    fraction = position - lower

    return (
        ordered[lower]
        + fraction
        * (ordered[upper] - ordered[lower])
    )

def calculate_tag_metrics(results):
    """Calculate micro-averaged multi-label tag metrics."""

    tp = 0
    fp = 0
    fn = 0
    exact_matches = 0

    for result in results:

        expected = set(result["expected_tags"])
        predicted = set(result["predicted_tags"])

        tp += len(expected & predicted)

        fp += len(predicted - expected)

        fn += len(expected - predicted)

        if expected == predicted:
            exact_matches += 1

    precision = safe_divide(tp, tp + fp)

    recall = safe_divide(tp, tp + fn)

    return {
        "precision": precision,
        "recall": recall,
        "f1": calculate_f1(precision, recall),
        "exact_match": safe_divide(
            exact_matches, len(results)
        ),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn
    }

def calculate_review_metrics(results):
    """Calculate binary classification metrics."""

    tp = fp = tn = fn = 0

    for result in results:

        expected = result["expected_needs_review"]

        predicted = result["predicted_needs_review"]

        if expected and predicted:
            tp += 1

        elif not expected and predicted:
            fp += 1

        elif expected and not predicted:
            fn += 1

        else:
            tn += 1

    precision = safe_divide(tp, tp + fp)

    recall = safe_divide(tp, tp + fn)

    return {
        "accuracy": safe_divide(
            tp + tn, len(results)
        ),
        "precision": precision,
        "recall": recall,
        "f1": calculate_f1(precision, recall),
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn
    }

def calculate_latency_metrics(results):
    """Summarize measured drafting latency."""

    values = [
        result["latency_seconds"]
        for result in results
    ]

    if not values:

        return {
            "mean": 0.0,
            "median": 0.0,
            "p95": 0.0,
            "min": 0.0,
            "max": 0.0,
            "total": 0.0
        }

    return {
        "mean": mean(values),
        "median": calculate_percentile(values, 50),
        "p95": calculate_percentile(values, 95),
        "min": min(values),
        "max": max(values),
        "total": sum(values)
    }

def identify_failures(results):
    """Identify incorrect tags and review flags."""

    failures = []

    for result in results:

        expected = set(result["expected_tags"])

        predicted = set(result["predicted_tags"])

        missing_tags = sorted(
            expected - predicted
        )

        extra_tags = sorted(
            predicted - expected
        )

        review_mismatch = (
            result["expected_needs_review"]
            != result["predicted_needs_review"]
        )

        if missing_tags or extra_tags or review_mismatch:

            failures.append({
                "sample_id": result["sample_id"],
                "missing_tags": missing_tags,
                "extra_tags": extra_tags,
                "expected_needs_review":
                    result["expected_needs_review"],
                "predicted_needs_review":
                    result["predicted_needs_review"],
                "review_mismatch": review_mismatch,
                "drafted_by": result["drafted_by"]
            })

    return failures

def calculate_consistency(runs):
    """Compare tags and flags across repeated runs."""

    if len(runs) < 2:
        raise ValueError(
            "At least two runs are required"
        )

    indexed_runs = [
        {
            result["sample_id"]: result
            for result in run
        }
        for run in runs
    ]

    sample_ids = set(indexed_runs[0])

    if any(
        set(run) != sample_ids
        for run in indexed_runs
    ):
        raise ValueError(
            "Evaluation runs contain different sample IDs"
        )

    stable_tags = 0
    stable_flags = 0
    stable_both = 0
    changed_samples = []

    for sample_id in sorted(sample_ids):

        predictions = [
            run[sample_id]
            for run in indexed_runs
        ]

        tag_sets = {
            frozenset(
                prediction["predicted_tags"]
            )
            for prediction in predictions
        }

        flags = {
            prediction["predicted_needs_review"]
            for prediction in predictions
        }

        tags_stable = len(tag_sets) == 1

        flags_stable = len(flags) == 1

        stable_tags += int(tags_stable)

        stable_flags += int(flags_stable)

        stable_both += int(
            tags_stable and flags_stable
        )

        if not tags_stable or not flags_stable:
            changed_samples.append(sample_id)

    total = len(sample_ids)

    return {
        "tag_consistency": safe_divide(
            stable_tags, total
        ),
        "flag_consistency": safe_divide(
            stable_flags, total
        ),
        "combined_consistency": safe_divide(
            stable_both, total
        ),
        "changed_samples": changed_samples
    }

def summarize_results(results):
    """Calculate all metrics for an evaluation run."""

    sources = Counter(
        result["drafted_by"]
        for result in results
    )

    return {
        "sample_count": len(results),
        "tags": calculate_tag_metrics(results),
        "review": calculate_review_metrics(results),
        "latency": calculate_latency_metrics(results),
        "failures": identify_failures(results),
        "sources": dict(sources),
        "fallback_rate": safe_divide(
            sources["offline_fallback"],
            len(results)
        )
    }