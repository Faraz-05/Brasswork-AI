
import argparse
from collections import defaultdict, Counter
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

from src.checkpoint import (
    create_input_fingerprint,
    load_existing_drafts,
    save_checkpoint,
    save_metadata,
    load_metadata
)


def run_pipeline(
    input_dir,
    output_dir,
    offline=False,
    resume=False
):
    """Execute the application processing pipeline."""

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    # Prevent accidental modification of input data.
    if (
        output_dir.resolve() == input_dir.resolve()
        or input_dir.resolve() in output_dir.resolve().parents
    ):
        raise ValueError(
            "Output must be outside the input data folder"
        )

    if offline and resume:
        raise ValueError(
            "--resume is only supported in hosted LLM mode"
        )

    applications_path = input_dir / "applications.jsonl"
    areas_path = input_dir / "areas.json"

    if not applications_path.is_file():
        raise FileNotFoundError(applications_path)

    if not areas_path.is_file():
        raise FileNotFoundError(areas_path)

    # Initialize the hosted model only in online mode.
    drafter = None

    if not offline:

        from src.llm_client import LLMDrafter

        drafter = LLMDrafter.from_env()

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    drafts_path = output_dir / "drafts.jsonl"

    checkpoint_path = (
        output_dir / "drafts_checkpoint.jsonl"
    )

    metadata_path = (
        output_dir / "checkpoint_metadata.json"
    )

    # Step 1: Load and validate applications.
    print("[1/5] Loading and validating applications...")

    valid, rejected = load_applications(
        applications_path
    )

    write_rejected_csv(
        rejected,
        output_dir / "rejected.csv"
    )

    # Step 2: Deduplicate applications.
    print("[2/5] Identifying superseded applications...")

    current, superseded = deduplicate_applications(
        valid
    )

    write_superseded_csv(
        superseded,
        output_dir / "superseded.csv"
    )

    # Step 3: Execute deterministic rule checks.
    print("[3/5] Running deterministic rule checks...")

    config = load_area_rules(areas_path)

    rule_results = run_rule_checks(
        current,
        config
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

    current_ids = {
        application["application_id"]
        for application in current
    }

    # Prepare resume state.
    existing_drafts = {}

    reused_drafts = 0
    newly_generated = 0

    if not offline:

        fingerprint = create_input_fingerprint(
            input_dir
        )

        metadata = {
            "input_fingerprint": fingerprint,
            "model": drafter.model
        }

        if resume:

            previous_metadata = load_metadata(
                metadata_path
            )

            if previous_metadata is not None:

                if previous_metadata != metadata:
                    raise ValueError(
                        "Input files or model have changed. "
                        "Run without --resume."
                    )

            elif checkpoint_path.exists():

                raise ValueError(
                    "Checkpoint metadata is missing. "
                    "Run without --resume."
                )

            elif drafts_path.exists():

                # Migration of outputs from the older pipeline.
                print(
                    "Warning: Existing drafts have no input "
                    "fingerprint. Reuse assumes unchanged "
                    "input files and drafting logic."
                )

            if checkpoint_path.exists():

                existing_drafts = load_existing_drafts(
                    checkpoint_path
                )

            elif drafts_path.exists():

                existing_drafts = load_existing_drafts(
                    drafts_path
                )

            # Keep only current applications.
            existing_drafts = {
                app_id: draft
                for app_id, draft in existing_drafts.items()
                if app_id in current_ids
            }

            reusable = sum(
                1
                for draft in existing_drafts.values()
                if draft["drafted_by"] == "llm"
                and draft["model"] == drafter.model
            )

            print("\nResume information")
            print("-" * 40)
            print(f"Existing drafts: {len(existing_drafts)}")
            print(f"Reusable LLM drafts: {reusable}")
            print(
                f"Applications remaining: "
                f"{len(current) - reusable}"
            )
            print()

        else:

            # A fresh hosted run must not reuse stale state.
            checkpoint_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)

        save_metadata(
            metadata_path,
            metadata
        )

        save_checkpoint(
            existing_drafts,
            checkpoint_path
        )

    # Step 4: Generate application drafts.
    mode = "offline" if offline else "LLM"

    print(f"[4/5] Generating {mode} drafts...")

    drafts_by_id = dict(existing_drafts)

    try:

        for index, application in enumerate(
            current,
            start=1
        ):

            app_id = application["application_id"]

            application_rules = rules_by_application[
                app_id
            ]

            existing = drafts_by_id.get(app_id)

            # Preserve successful drafts from the same model.
            if (
                resume
                and existing is not None
                and existing["drafted_by"] == "llm"
                and existing["model"] == drafter.model
            ):

                reused_drafts += 1

                print(
                    f"[{index}/{len(current)}] "
                    f"{app_id}: reused",
                    flush=True
                )

                continue

            if offline:

                draft = generate_offline_draft(
                    application,
                    application_rules,
                    config
                )

            else:

                draft = drafter.generate(
                    application,
                    application_rules,
                    config
                )

            drafts_by_id[app_id] = draft

            newly_generated += 1

            # Save progress after every hosted application.
            if not offline:

                save_checkpoint(
                    drafts_by_id,
                    checkpoint_path
                )

                print(
                    f"[{index}/{len(current)}] "
                    f"{app_id}: {draft['drafted_by']}",
                    flush=True
                )

    except KeyboardInterrupt:

        if not offline:

            save_checkpoint(
                drafts_by_id,
                checkpoint_path
            )

            print(
                "\nExecution interrupted. "
                "Checkpoint saved."
            )

            print(
                "Run the same command with --resume "
                "to continue."
            )

        raise

    # Preserve the original current-application ordering.
    drafts = [
        drafts_by_id[application["application_id"]]
        for application in current
    ]

    # Step 5: Write final output files.
    print("[5/5] Writing output files...")

    write_drafts_jsonl(
        drafts,
        drafts_path
    )

    duplicate_ids = (
        len(valid)
        - len(current)
        - len(superseded)
    )

    draft_sources = Counter(
        draft["drafted_by"]
        for draft in drafts
    )

    stats = {
        "total": len(valid) + len(rejected),
        "valid": len(valid),
        "rejected": len(rejected),
        "superseded": len(superseded),
        "duplicate_ids": duplicate_ids,
        "current": len(current),
        "rule_checks": len(rule_results),
        "drafts": len(drafts),
        "llm_drafts": draft_sources["llm"],
        "offline_drafts": draft_sources["offline"],
        "fallback_drafts": draft_sources["offline_fallback"],
        "reused_drafts": reused_drafts,
        "newly_generated": newly_generated
    }

    if not offline:

        stats.update(
            drafter.get_statistics()
        )

    print("\nPipeline execution summary")
    print("-" * 40)

    for key, value in stats.items():

        print(
            f"{key.replace('_', ' ').title()}: {value}"
        )

    print(
        f"\nOutput directory: {output_dir.resolve()}"
    )

    if not offline and drafts and not stats["llm_drafts"]:

        raise ValueError(
            "No LLM drafts succeeded. "
            "Fallback files were written, "
            "but check the model configuration."
        )

    if stats["fallback_drafts"] > 0:

        print(
            f"\nWarning: {stats['fallback_drafts']} "
            "applications used offline fallback."
        )

        print(
            "Use --resume to retry unsuccessful drafts."
        )

    print("\nPipeline completed successfully.")

    return stats


def main():
    """Command-line entry point."""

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

    parser.add_argument(
        "--resume",
        action="store_true",
        help="Reuse successful drafts and retry remaining applications"
    )

    args = parser.parse_args()

    try:

        run_pipeline(
            args.input,
            args.output,
            offline=args.offline,
            resume=args.resume
        )

    except (
        FileNotFoundError,
        ValueError
    ) as error:

        parser.exit(
            status=1,
            message=f"Error: {error}\n"
        )

    except KeyboardInterrupt:

        parser.exit(
            status=130,
            message="\nPipeline stopped by user.\n"
        )


if __name__ == "__main__":
    main()
