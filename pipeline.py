
import argparse
from collections import defaultdict
from pathlib import Path

from src.validation import (
    load_applications,
    write_rejected_csv
)

from src.deduplication import (
    deduplicate_applications,
    write_superseded_csv
)

from src.rules import (
    load_area_rules,
    run_rule_checks,
    write_rule_checks_csv
)

from src.drafting import (
    generate_offline_draft,
    write_drafts_jsonl
)

def run_pipeline(input_dir, output_dir, offline=False):
    """Execute the application processing pipeline."""

    if not offline:
        raise NotImplementedError(
            "Online drafting is not implemented yet. "
            "Use --offline."
        )

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    if (
        output_dir.resolve() == input_dir.resolve()
        or input_dir.resolve() in output_dir.resolve().parents
    ):
        raise ValueError(
            "Output must be outside the input data folder"
        )

    applications_path = input_dir / "applications.jsonl"
    areas_path = input_dir / "areas.json"

    if not applications_path.is_file():
        raise FileNotFoundError(applications_path)

    if not areas_path.is_file():
        raise FileNotFoundError(areas_path)

    output_dir.mkdir(
        parents=True, exist_ok=True
    )

    print("[1/5] Loading and validating applications...")

    valid, rejected = load_applications(
        applications_path
    )

    write_rejected_csv(
        rejected,
        output_dir / "rejected.csv"
    )

    print("[2/5] Identifying superseded applications...")

    current, superseded = deduplicate_applications(
        valid
    )

    write_superseded_csv(
        superseded,
        output_dir / "superseded.csv"
    )

    print("[3/5] Running deterministic rule checks...")

    config = load_area_rules(areas_path)

    rule_results = run_rule_checks(
        current, config
    )

    write_rule_checks_csv(
        rule_results,
        output_dir / "rule_checks.csv"
    )

    rules_by_application = defaultdict(list)

    for row in rule_results:

        rules_by_application[
            row["application_id"]
        ].append(row)

    print("[4/5] Generating offline drafts...")

    drafts = []

    for application in current:

        app_id = application["application_id"]

        draft = generate_offline_draft(
            application,
            rules_by_application[app_id],
            config
        )

        drafts.append(draft)

    print("[5/5] Writing output files...")

    write_drafts_jsonl(
        drafts,
        output_dir / "drafts.jsonl"
    )

    duplicate_ids = (
        len(valid)
        - len(current)
        - len(superseded)
    )

    stats = {
        "total": len(valid) + len(rejected),
        "valid": len(valid),
        "rejected": len(rejected),
        "superseded": len(superseded),
        "duplicate_ids": duplicate_ids,
        "current": len(current),
        "rule_checks": len(rule_results),
        "drafts": len(drafts)
    }

    print("\nPipeline completed successfully")
    print("-" * 40)

    for key, value in stats.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print(f"\nOutput directory: {output_dir.resolve()}")

    return stats

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Brasswork AI application review pipeline"
        )
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Input data folder"
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output folder"
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Generate drafts without network calls"
    )

    args = parser.parse_args()

    try:
        run_pipeline(
            args.input,
            args.output,
            offline=args.offline
        )

    except (
        FileNotFoundError,
        ValueError,
        NotImplementedError
    ) as error:

        parser.exit(
            status=1,
            message=f"Error: {error}\n"
        )

if __name__ == "__main__":
    main()