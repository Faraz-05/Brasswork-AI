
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