# Changelog

All notable changes to Brasswork AI are documented in this file.

## [1.0.0] - 2026-12-07

### Added

- Hosted LLM drafting through an OpenAI-compatible chat completions API.
- Environment-based model and provider configuration.
- Structured prompts with safeguards against applicant-provided instructions.
- Pydantic validation of model-generated drafts.
- Exact source evidence verification and open-area suggestion validation.
- Detection of recognized decision-making language in generated drafts.
- Explicit offline fallback for unsuccessful hosted generations.
- Configurable request throttling and bounded retries.
- Provider-aware retry delays and API error reporting.
- Resumable hosted execution using `--resume`.
- Automatic checkpoint persistence, input fingerprinting and model consistency checks.
- API request, token usage and rate-limit statistics.
- Streamlit-based human application review dashboard.
- Application search, filtering and review progress tracking.
- Original application, deterministic rule and AI-generated draft views.
- Explicit human decision confirmation.
- Persistent SQLite decision storage and append-only decision history.
- Latest-decision CSV export.
- Repeated offline and hosted evaluation using the supplied staff-labelled sample.
- Tag precision, recall, F1-score and exact-match metrics.
- Review flag classification metrics.
- Run-to-run consistency and drafting latency measurements.
- Failure analysis and automatically generated evaluation reports.
- Raw evaluation results for reproducibility.
- System design documentation and AI development audit log.
- Generated hosted pipeline outputs and measured evaluation results.
- Automated tests for hosted drafting, checkpoint recovery, decision storage, review data and evaluation.

### Fixed

- Unavailable hosted model configuration.
- Insufficient provider error logging.
- Excessive fallback generation caused by inadequate rate-limit handling.
- Repeated retries for oversized API requests.
- Handling of empty optional environment configuration values.

### Verification

- Processed 210 supplied application records.
- Identified 207 valid records and 3 rejected records.
- Retained 205 current applications after deduplication.
- Generated 962 deterministic rule checks.
- Produced 204 hosted drafts and 1 explicitly labelled offline fallback.
- Evaluated 30 labelled samples across two runs per drafting mode.
- Completed 175 automated tests successfully.
- Verified offline and hosted execution on an alternative dataset from a clean repository clone.
- Verified the v0.1 milestone independently with all 82 original tests passing.
- Confirmed dependency compatibility and successful Python compilation.

### Known Limitations

- Applicant identity matching is heuristic.
- Conflicting records sharing an application ID are not separately reported.
- Hosted model execution depends on provider availability and rate limits.
- Structured output validation cannot guarantee semantic correctness.
- Drafting may miss cases requiring additional human attention.
- The review application is a local prototype without production authentication or role-based access control.

## [0.1.0] - Offline Pipeline Milestone

### Added

- Initial project structure and dependency configuration.
- Original assignment datasets.
- Environment variable template and credential exclusions.
- Git-based feature development workflow.
- JSONL ingestion with line-level error handling.
- Mandatory application field validation.
- Timezone-aware submission timestamp validation.
- Rejected record reporting.
- Applicant identity matching using normalized names, dates of birth and contact information.
- Latest-submission selection and duplicate application ID handling.
- Protection against merging applicants sharing family contacts.
- Superseded submission reporting.
- Dynamic makerspace area configuration.
- Deterministic area status, age and guardian checks.
- Calendar-based induction validity checks.
- Timezone-aware availability overlap and cross-midnight scheduling checks.
- Deterministic rule-check reporting.
- Pydantic schemas for structured application drafts.
- Offline keyword-based multi-label tagging.
- Exact source evidence extraction.
- Open-area suggestions and staff clarification questions.
- Command-line pipeline with network-free offline execution.
- Input directory protection.
- Offline installation and execution documentation.
- 82 automated tests covering validation, deduplication, rule checking, drafting and pipeline integration.

### Verification

- Successfully processed the supplied dataset without a model endpoint or API credentials.
- Generated all four required pipeline output files.
- Retained 205 current applications and generated 962 rule checks.
- Completed all 82 automated tests successfully.