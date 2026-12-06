
import argparse
import json
import time

from pathlib import Path
from datetime import datetime, timezone

from src.rules import load_area_rules
from src.drafting import generate_offline_draft
from src.schemas import Draft

from src.evaluation import (
    load_labelled_samples,
    prepare_application,
    summarize_results,
    calculate_consistency
)


def evaluate_run(
    samples,
    config,
    mode,
    run_number,
    drafter=None
):
    """Execute one evaluation run."""

    results = []

    print(
        f"\nMode: {mode} | Run: {run_number}"
    )

    for index, sample in enumerate(
        samples, start=1
    ):

        # Expected labels are not included in model input.
        application = prepare_application(sample)

        # Labelled samples contain short application text,
        # not complete information for deterministic rules.
        rule_results = []

        start = time.perf_counter()

        if mode == "offline":

            draft = generate_offline_draft(
                application,
                rule_results,
                config
            )

        elif mode == "hosted":

            if drafter is None:
                raise ValueError(
                    "Hosted evaluation requires a drafter"
                )

            draft = drafter.generate(
                application,
                rule_results,
                config
            )

        else:

            raise ValueError(
                f"Unsupported evaluation mode: {mode}"
            )

        latency = time.perf_counter() - start

        draft = Draft.model_validate(
            draft
        ).model_dump()

        result = {
            "sample_id": sample["sample_id"],
            "expected_tags": sample["expected_tags"],
            "predicted_tags": draft["tags"],

            "expected_needs_review":
                sample["expected_needs_review"],

            "predicted_needs_review":
                draft["needs_review"],

            "drafted_by": draft["drafted_by"],
            "model": draft["model"],
            "latency_seconds": latency,
            "draft": draft
        }

        results.append(result)

        print(
            f"[{index}/{len(samples)}] "
            f"{sample['sample_id']} | "
            f"{draft['drafted_by']} | "
            f"{latency:.3f}s",
            flush=True
        )

    return results


def evaluate_mode(
    samples,
    config,
    mode,
    runs,
    drafter=None
):
    """Evaluate one drafting mode repeatedly."""

    all_runs = []

    for run_number in range(1, runs + 1):

        results = evaluate_run(
            samples=samples,
            config=config,
            mode=mode,
            run_number=run_number,
            drafter=drafter
        )

        all_runs.append(results)

    combined_results = [
        result
        for run in all_runs
        for result in run
    ]

    run_summaries = [
        summarize_results(run)
        for run in all_runs
    ]

    # Separate successful LLM generations from fallbacks.
    successful_llm_results = [
        result
        for result in combined_results
        if result["drafted_by"] == "llm"
    ]

    # Only compare model consistency on samples that
    # successfully used the LLM in every run.
    successful_ids = set.intersection(*[
        {
            result["sample_id"]
            for result in run
            if result["drafted_by"] == "llm"
        }
        for run in all_runs
    ])

    llm_consistency = None

    if successful_ids:

        successful_runs = [
            [
                result
                for result in run
                if result["sample_id"] in successful_ids
            ]
            for run in all_runs
        ]

        llm_consistency = calculate_consistency(
            successful_runs
        )

    return {
        "mode": mode,
        "model": (
            drafter.model
            if mode == "hosted"
            else ""
        ),
        "number_of_runs": runs,
        "sample_count": len(samples),
        "total_generations": len(combined_results),
        "runs": all_runs,
        "run_summaries": run_summaries,

        "overall": summarize_results(
            combined_results
        ),

        "consistency": calculate_consistency(
            all_runs
        ),

        "llm_only": (
            summarize_results(
                successful_llm_results
            )
            if successful_llm_results
            else None
        ),

        "llm_consistency": llm_consistency,

        "llm_consistency_sample_count":
            len(successful_ids)
    }


def percentage(value):
    """Format a ratio as a percentage."""

    return f"{value * 100:.2f}%"


def display_tags(tags):
    """Format tags for Markdown tables."""

    return ", ".join(tags) if tags else "-"


def append_metrics(lines, summary):
    """Append calculated metrics to a Markdown report."""

    tags = summary["tags"]
    review = summary["review"]
    latency = summary["latency"]

    lines.extend([
        "| Metric | Result |",
        "|---|---:|",

        f"| Evaluated drafts | "
        f"{summary['sample_count']} |",

        f"| Tag precision | "
        f"{percentage(tags['precision'])} |",

        f"| Tag recall | "
        f"{percentage(tags['recall'])} |",

        f"| Tag F1-score | "
        f"{percentage(tags['f1'])} |",

        f"| Exact tag match | "
        f"{percentage(tags['exact_match'])} |",

        f"| Review flag accuracy | "
        f"{percentage(review['accuracy'])} |",

        f"| Review flag precision | "
        f"{percentage(review['precision'])} |",

        f"| Review flag recall | "
        f"{percentage(review['recall'])} |",

        f"| Review flag F1-score | "
        f"{percentage(review['f1'])} |",

        f"| Review false positives | "
        f"{review['false_positives']} |",

        f"| Review false negatives | "
        f"{review['false_negatives']} |",

        f"| Mean latency | "
        f"{latency['mean']:.4f} s |",

        f"| Median latency | "
        f"{latency['median']:.4f} s |",

        f"| P95 latency | "
        f"{latency['p95']:.4f} s |",

        f"| Minimum latency | "
        f"{latency['min']:.4f} s |",

        f"| Maximum latency | "
        f"{latency['max']:.4f} s |",

        f"| Total drafting time | "
        f"{latency['total']:.4f} s |",

        f"| Offline fallback rate | "
        f"{percentage(summary['fallback_rate'])} |",

        ""
    ])


def append_consistency(lines, consistency):
    """Append run-to-run consistency metrics."""

    lines.extend([
        "| Metric | Result |",
        "|---|---:|",

        f"| Tag consistency | "
        f"{percentage(consistency['tag_consistency'])} |",

        f"| Review flag consistency | "
        f"{percentage(consistency['flag_consistency'])} |",

        f"| Combined consistency | "
        f"{percentage(consistency['combined_consistency'])} |",

        f"| Samples with changed predictions | "
        f"{len(consistency['changed_samples'])} |",

        "",

        "**Changed sample IDs:** "
        + display_tags(
            consistency["changed_samples"]
        ),

        ""
    ])


def generate_report(evaluation, output_path):
    """Generate a Markdown report from measured results."""

    lines = [
        "# Brasswork AI — Drafting Evaluation",
        "",
        f"Generated at: {evaluation['generated_at']}",
        "",
        "## Evaluation methodology",
        "",
        f"- Labelled samples: {evaluation['sample_count']}",
        f"- Repeated runs per mode: {evaluation['runs']}",
        "- Reference labels were assigned by staff.",
        "- Expected labels were excluded from model input.",
        "- Tags are evaluated as unordered sets.",
        "- Tag precision, recall and F1 are micro-averaged.",
        "- Review flags are evaluated as binary predictions.",
        "- Consistency measures unchanged tags and flags.",
        "- Latency includes drafting, validation, retries "
        "and configured request waiting.",
        "- Zero-denominator metrics are reported as zero.",
        "- All final decisions remain the responsibility "
        "of human reviewers.",
        "",
        "## Performance comparison",
        "",
        "| Mode | Tag F1 | Exact tag match | "
        "Flag accuracy | Flag recall | "
        "Mean latency | Fallback rate |",

        "|---|---:|---:|---:|---:|---:|---:|"
    ]

    for mode, result in evaluation["modes"].items():

        summary = result["overall"]

        lines.append(
            f"| {mode} | "
            f"{percentage(summary['tags']['f1'])} | "
            f"{percentage(summary['tags']['exact_match'])} | "
            f"{percentage(summary['review']['accuracy'])} | "
            f"{percentage(summary['review']['recall'])} | "
            f"{summary['latency']['mean']:.4f} s | "
            f"{percentage(summary['fallback_rate'])} |"
        )

    lines.append("")

    for mode, result in evaluation["modes"].items():

        lines.extend([
            f"## {mode.title()} evaluation",
            "",
            f"- Model: {result['model'] or 'Not applicable'}",
            f"- Unique samples: {result['sample_count']}",
            f"- Total generations: "
            f"{result['total_generations']}",
            "",
            "### Overall metrics",
            ""
        ])

        append_metrics(
            lines,
            result["overall"]
        )

        lines.extend([
            "### Draft sources",
            ""
        ])

        for source, count in (
            result["overall"]["sources"].items()
        ):

            lines.append(
                f"- {source}: {count}"
            )

        lines.extend([
            "",
            "### Individual run results",
            "",
            "| Run | Tag F1 | Exact match | "
            "Flag accuracy | Flag recall | "
            "Mean latency | Fallback rate |",

            "|---|---:|---:|---:|---:|---:|---:|"
        ])

        for index, summary in enumerate(
            result["run_summaries"], start=1
        ):

            lines.append(
                f"| {index} | "
                f"{percentage(summary['tags']['f1'])} | "
                f"{percentage(summary['tags']['exact_match'])} | "
                f"{percentage(summary['review']['accuracy'])} | "
                f"{percentage(summary['review']['recall'])} | "
                f"{summary['latency']['mean']:.4f} s | "
                f"{percentage(summary['fallback_rate'])} |"
            )

        lines.extend([
            "",
            "### Run-to-run consistency",
            ""
        ])

        append_consistency(
            lines,
            result["consistency"]
        )

        if mode == "hosted":

            lines.extend([
                "### Successful LLM drafts only",
                ""
            ])

            if result["llm_only"]:

                append_metrics(
                    lines,
                    result["llm_only"]
                )

                lines.append(
                    "These metrics exclude offline "
                    "fallback drafts and therefore "
                    "represent only successful model "
                    "generations."
                )

            else:

                lines.append(
                    "No successful hosted drafts. "
                    "Model-only metrics are unavailable."
                )

            lines.extend([
                "",
                "### LLM-only consistency",
                "",
                f"Samples with successful LLM drafts "
                f"in every run: "
                f"{result['llm_consistency_sample_count']}",
                ""
            ])

            if result["llm_consistency"]:

                append_consistency(
                    lines,
                    result["llm_consistency"]
                )

            else:

                lines.append(
                    "Insufficient successful generations "
                    "for LLM-only consistency measurement."
                )

        lines.extend([
            "",
            "### Failure analysis",
            "",
            "| Run | Sample | Missing tags | "
            "Extra tags | Expected flag | "
            "Predicted flag | Draft source |",

            "|---|---|---|---|---|---|---|"
        ])

        failure_count = 0

        for run_number, summary in enumerate(
            result["run_summaries"], start=1
        ):

            for failure in summary["failures"]:

                failure_count += 1

                lines.append(
                    f"| {run_number} | "
                    f"{failure['sample_id']} | "
                    f"{display_tags(failure['missing_tags'])} | "
                    f"{display_tags(failure['extra_tags'])} | "
                    f"{failure['expected_needs_review']} | "
                    f"{failure['predicted_needs_review']} | "
                    f"{failure['drafted_by']} |"
                )

        if failure_count == 0:

            lines.append(
                "| - | No mismatches | - | - | - | - | - |"
            )

        lines.extend([
            "",
            f"Total prediction mismatches: {failure_count}",
            ""
        ])

    if "api_statistics" in evaluation:

        lines.extend([
            "## Hosted API usage",
            ""
        ])

        for key, value in (
            evaluation["api_statistics"].items()
        ):

            label = key.replace("_", " ").title()

            lines.append(
                f"- {label}: {value}"
            )

        lines.append("")

    lines.extend([
        "## Limitations",
        "",
        "- The labelled sample is small and may not "
        "represent all real-world applications.",
        "- Staff labels are reference annotations, "
        "not independently verified universal ground truth.",
        "- Samples contain short application text rather "
        "than complete applicant and availability data.",
        "- Deterministic eligibility checks are not "
        "evaluated by this drafting benchmark.",
        "- Hosted pipeline metrics include fallback "
        "drafts; successful LLM metrics are shown separately.",
        "- LLM-only metrics may be affected by selection "
        "bias because failed generations are excluded.",
        "- Consistency measures tags and review flags, "
        "not identical generated prose.",
        "- Latency depends on provider availability, "
        "hardware, network conditions and throttling.",
        "- A review flag is not an approval or rejection.",
        ""
    ])

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return output_path


def save_results(evaluation, output_path):
    """Save raw results for reproducibility."""

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        json.dumps(
            evaluation,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


def run_evaluation(
    input_dir="data",
    output_dir="output",
    mode="both",
    runs=2
):
    """Run the complete evaluation framework."""

    if runs < 2:

        raise ValueError(
            "At least two runs are required "
            "to measure consistency"
        )

    if mode not in {
        "offline", "hosted", "both"
    }:

        raise ValueError(
            f"Invalid evaluation mode: {mode}"
        )

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    if (
        output_dir.resolve() == input_dir.resolve()
        or input_dir.resolve()
        in output_dir.resolve().parents
    ):

        raise ValueError(
            "Output must be outside the input data folder"
        )

    samples = load_labelled_samples(
        input_dir / "labelled_sample.jsonl"
    )

    config = load_area_rules(
        input_dir / "areas.json"
    )

    print(
        f"Loaded {len(samples)} labelled samples"
    )

    evaluation = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "sample_count": len(samples),
        "runs": runs,
        "modes": {}
    }

    modes = (
        ["offline", "hosted"]
        if mode == "both"
        else [mode]
    )

    for current_mode in modes:

        drafter = None

        if current_mode == "hosted":

            from src.llm_client import LLMDrafter

            drafter = LLMDrafter.from_env()

        result = evaluate_mode(
            samples=samples,
            config=config,
            mode=current_mode,
            runs=runs,
            drafter=drafter
        )

        evaluation["modes"][
            current_mode
        ] = result

        if drafter is not None:

            evaluation["api_statistics"] = (
                drafter.get_statistics()
            )

        # Persist completed modes before starting another.
        save_results(
            evaluation,
            output_dir / "eval_results.json"
        )

        generate_report(
            evaluation,
            output_dir / "eval.md"
        )

        print(
            f"\nCompleted {current_mode} evaluation."
        )

    print("\nEvaluation completed.")

    print(
        f"Report: "
        f"{output_dir / 'eval.md'}"
    )

    print(
        f"Raw results: "
        f"{output_dir / 'eval_results.json'}"
    )

    if (
        "hosted" in evaluation["modes"]
        and evaluation["modes"]["hosted"]["llm_only"]
        is None
    ):

        raise ValueError(
            "Hosted evaluation produced no successful "
            "LLM drafts. Check API configuration."
        )

    return evaluation


def main():

    parser = argparse.ArgumentParser(
        description="Evaluate Brasswork AI drafting"
    )

    parser.add_argument(
        "--input",
        default="data"
    )

    parser.add_argument(
        "--output",
        default="output"
    )

    parser.add_argument(
        "--mode",
        choices=["offline", "hosted", "both"],
        default="both"
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=2
    )

    args = parser.parse_args()

    try:

        run_evaluation(
            input_dir=args.input,
            output_dir=args.output,
            mode=args.mode,
            runs=args.runs
        )

    except (ValueError, FileNotFoundError) as error:

        parser.exit(
            status=1,
            message=f"Error: {error}\n"
        )

    except KeyboardInterrupt:

        parser.exit(
            status=130,
            message="\nEvaluation interrupted.\n"
        )


if __name__ == "__main__":
    main()
