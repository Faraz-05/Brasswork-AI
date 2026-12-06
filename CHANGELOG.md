
# Changelog

All notable changes to Brasswork AI will be documented here.

## [Unreleased]

### Added
- Initial project structure.
- Python virtual environment and dependency configuration.
- Original assignment datasets.
- Environment variable template for LLM integration.
- Git-based feature development workflow.
- Git ignore configuration for credentials and runtime files.

- JSONL application ingestion with line-level error handling.
- Mandatory application field validation.
- Timezone-aware submission timestamp validation.
- Rejected record reporting through rejected.csv.
- Automated tests for malformed and incomplete applications.

- Applicant identity matching using normalized name,
  date of birth and contact information.
- Latest-submission selection using timezone-aware timestamps.
- Duplicate application ID handling.
- Protection against merging applicants sharing family contacts.
- Superseded submission reporting through superseded.csv.
- Automated tests for identity matching and deduplication.

- Dynamic makerspace rule configuration.
- Deterministic area status checks.
- Reference-date-based age calculation.
- Minimum age and guardian validation.
- Calendar-based induction expiry checks.
- Timezone-aware availability overlap calculation.
- Cross-midnight availability handling.
- Rule check reporting through rule_checks.csv.
- 27 automated tests covering business rule edge cases.


- Pydantic schemas for structured application review drafts.
- Deterministic offline multi-label tagging.
- Exact source evidence extraction.
- Open-area suggestions based on application text.
- Human review flags and staff clarification questions.
- Command-line pipeline with offline execution.
- Input directory protection.
- Drafting and end-to-end integration tests.
- Offline pipeline installation and execution documentation.

### Added

- Configurable hosted LLM request throttling.
- Provider-aware retry delays and bounded retries.
- Resumable hosted pipeline execution using `--resume`.
- Automatic checkpoint persistence after each application.
- Input fingerprinting and model consistency checks.
- API request, token usage and rate-limit statistics.
- Checkpoint persistence and recovery unit tests.

### Fixed

- Unavailable hosted model configuration.
- Insufficient API error logging.
- Excessive fallback generation caused by inadequate rate-limit handling.
- Repeated retries for oversized API requests.

### Added

- Streamlit-based human application review dashboard.
- Application search and filtering.
- Dashboard statistics and review progress tracking.
- Original application, deterministic rule and generated draft views.
- Explicit human decision confirmation.
- Persistent SQLite decision storage.
- Append-only decision history.
- Latest-decision CSV export.
- Automated tests for decision persistence, validation, filtering and review data integration.

### Added

- Repeated drafting evaluation using the supplied staff-labelled sample.
- Offline and hosted evaluation modes.
- Multi-label tag precision, recall, F1-score and exact-match metrics.
- Binary review flag classification metrics.
- Run-to-run prediction consistency measurement.
- Drafting latency measurement and percentile statistics.
- Failure analysis identifying missing tags, extra tags and review flag mismatches.
- Separate successful LLM and overall hosted pipeline metrics.
- Automatically generated Markdown evaluation report.
- Raw JSON evaluation results for reproducibility.
- Automated tests for evaluation calculations, data validation and integration.