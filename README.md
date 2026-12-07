# Brasswork AI

**AI drafts, a person decides.**

A human-in-the-loop application review system for Brasswork Makerspace, developed for the CMTPL AI and Data Science Internship 2027 assignment.

Brasswork AI combines deterministic rule checking, structured LLM drafting and human decision-making to assist staff in reviewing makerspace applications without delegating final decisions to artificial intelligence.

## Features

- JSONL application ingestion and validation.
- Duplicate detection and latest-submission selection.
- Deterministic eligibility and scheduling checks.
- OpenAI-compatible hosted LLM drafting.
- Network-independent offline drafting.
- Structured response and evidence validation.
- Prompt injection mitigation.
- Configurable API throttling and retries.
- Checkpoint-based resumable execution.
- Interactive Streamlit review dashboard.
- Persistent human decisions and revision history.
- CSV decision export.
- Reproducible drafting evaluation and failure analysis.

## System Architecture

```text
Applications JSONL + Area Configuration
                  |
          Input Validation
                  |
           Deduplication
                  |
       Deterministic Rule Engine
                  |
        Advisory Draft Generation
           /                \
     Hosted LLM          Offline
           \                /
         Structured Validation
                  |
       Streamlit Review Dashboard
                  |
           Human Decision
                  |
       SQLite History + CSV Export
```

The language model provides advisory drafts only. Eligibility checks are implemented in Python, and final decisions remain with human staff.

## Live Deployment

Brasswork AI is deployed on Streamlit Community Cloud.

**Live Application:** [Launch Brasswork AI](https://faraz-05-brasswork-ai-app-9zhbrc.streamlit.app/)

The deployed application provides:

- Interactive application review dashboard.
- Application search and multi-criteria filtering.
- Original application inspection.
- Deterministic rule-check results.
- Hosted AI-generated and offline fallback drafts.
- Independent human decision recording.
- Decision revision history.
- CSV export of the latest human decisions.

The deployed dashboard uses pre-generated drafts and does not require an LLM API key for ordinary review operations.

### Deployment Limitations

- The application is a demonstration prototype, not a production staff management system.
- Human decisions are stored in SQLite. Cloud storage may be reset during application restarts or redeployments.
- Production authentication and role-based access control are not implemented.
- AI-generated drafts remain advisory, and all final decisions must be made by human staff.

## Demonstration Video

[Watch the Brasswork AI Product Demonstration](https://drive.google.com/file/d/1P6Wtom0LkaGvq4s51pa4VxgvRB_prmxr/view?usp=sharing)

The demonstration showcases the end-to-end processing pipeline,
offline and hosted drafting, deterministic rule checks,
human decision-making, fallback handling and evaluation results.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Hosted LLM integration | OpenAI-compatible API |
| Hosted model | openai/gpt-oss-120b |
| Hosted provider | Groq |
| Schema validation | Pydantic |
| Data processing | Python, Pandas |
| Review interface | Streamlit |
| Decision persistence | SQLite |
| Automated testing | Pytest |
| Version control | Git and GitHub |

## Installation

### Prerequisites

- Python 3.11 or newer recommended.
- Git.
- Internet access and API credentials only for hosted drafting.

Development and testing were performed using Python 3.13.6.

### Clone the repository

```bash
git clone https://github.com/Faraz-05/Brasswork-AI.git
cd Brasswork-AI
```

### Create a virtual environment

```bash
python -m venv .venv
```

Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Quick Start — Offline Mode

Offline mode requires no API key and makes no external model requests.

```bash
python pipeline.py --input data --output output_offline --offline
```

The pipeline validates applications, identifies superseded submissions, performs deterministic rule checks and generates offline advisory drafts.

Using a separate output directory preserves the hosted model results included in this repository.

## Hosted LLM Configuration

Create a `.env` file using `.env.example` as a template.

```dotenv
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-120b
LLM_API_KEY=your_api_key

LLM_REQUEST_INTERVAL=15
LLM_MAX_ATTEMPTS=5
```

| Variable | Description |
|---|---|
| LLM_BASE_URL | OpenAI-compatible API base URL |
| LLM_MODEL | Model identifier supported by the provider |
| LLM_API_KEY | Provider API credential |
| LLM_REQUEST_INTERVAL | Optional minimum request interval in seconds |
| LLM_MAX_ATTEMPTS | Optional maximum generation attempts |

The actual `.env` file is excluded from version control.

The implementation is not restricted to Groq. Other compatible endpoints can be configured using the environment variables.

### Run hosted drafting

```bash
python pipeline.py --input data --output output
```

### Resume an interrupted or partially successful run

```bash
python pipeline.py --input data --output output --resume
```

Resume mode preserves reusable successful LLM drafts and retries applications requiring generation.

Checkpoint metadata and input fingerprinting reduce the risk of reusing incompatible drafts.

If hosted generation fails, an explicitly labelled offline fallback draft is produced. No application decision is made automatically.

## Input Files

The supplied dataset is located in the `data/` directory.

| File | Description |
|---|---|
| applications.jsonl | Original application submissions |
| areas.json | Makerspace area rules and available slots |
| labelled_sample.jsonl | Staff-labelled drafting evaluation samples |

The original input files are not modified by the pipeline.

## Pipeline Output Files

| File | Description |
|---|---|
| rejected.csv | Invalid application records and rejection reasons |
| superseded.csv | Earlier submissions replaced by newer applications |
| rule_checks.csv | Deterministic rule-check results |
| drafts.jsonl | Structured advisory drafts |
| eval.md | Generated evaluation report |
| eval_results.json | Raw evaluation predictions and measurements |
| decisions.csv | Exported human decisions, generated through the review interface |

Local checkpoints and review databases are runtime artifacts and are excluded from version control.

## Deterministic Rule Engine

The rule engine evaluates requested areas using the supplied configuration.

Checks include:

- Whether the requested area is open.
- Minimum age and guardian requirements.
- Validity of previous induction records.
- Availability overlap with scheduled workshop slots.
- Timezone-aware availability comparison.

Rule results are represented as `pass`, `fail` or `unclear`, accompanied by explanatory details.

The LLM cannot override these deterministic results.

## Human Review Dashboard

Start the local review application:

```bash
streamlit run app.py
```

The dashboard allows staff to:

1. Filter and search the application queue.
2. Inspect the original application.
3. Review deterministic rule results.
4. Inspect the clearly labelled AI-generated draft.
5. Record an independent human decision.
6. Review previous decision history.
7. Export recorded decisions as CSV.

Supported human decisions:

- Book induction.
- Ask for more information.
- Decline.

Human decisions are stored separately from generated drafts in SQLite. Recording a new decision preserves the previous decision in the revision history.

A `needs_review` value of `false` does not mean that an application has been approved. Every application still requires human review.

## Full Dataset Processing Results

The following results were obtained from the supplied application dataset.

| Metric | Result |
|---|---:|
| Original application records | 210 |
| Valid records | 207 |
| Rejected records | 3 |
| Superseded submissions | 1 |
| Identical duplicate records | 1 |
| Current applications | 205 |
| Deterministic rule checks | 962 |
| Total advisory drafts | 205 |
| Successful hosted drafts | 204 |
| Offline fallback drafts | 1 |
| Hosted drafting success rate | 99.51% |

The final hosted output was produced through checkpoint-based resumable execution.

One application repeatedly encountered HTTP 413 from the provider and was retained as an explicitly labelled offline fallback.

The hosted drafting success rate measures successful draft generation, not prediction accuracy.

## Drafting Evaluation

The evaluation framework measures advisory drafting performance against the supplied staff-labelled dataset.

### Offline baseline

```bash
python evaluate.py --input data --output output_offline --mode offline --runs 2
```

### Hosted and offline comparison

```bash
python evaluate.py --input data --output output --mode both --runs 2
```

The evaluation excludes expected staff labels from model inputs.

Thirty unique labelled samples were evaluated twice per mode, producing 120 total evaluation drafts.

### Measured Results

| Metric | Offline | Hosted LLM |
|---|---:|---:|
| Tag precision | 92.86% | 88.76% |
| Tag recall | 92.86% | 94.05% |
| Tag F1-score | 92.86% | 91.33% |
| Exact tag match | 80.00% | 81.67% |
| Review flag accuracy | 93.33% | 95.00% |
| Review flag precision | 75.00% | 100.00% |
| Review flag recall | 75.00% | 62.50% |
| Review flag F1-score | 75.00% | 76.92% |
| Combined consistency | 100.00% | 80.00% |
| Evaluation fallback rate | 0.00% | 0.00% |

The hosted model completed all 60 evaluation generations successfully without rate-limit errors.

The deterministic baseline outperformed the hosted model on some metrics. These results demonstrate the importance of transparent evaluation and mandatory human oversight.

Detailed metrics, latency measurements and failure cases are available in [output/eval.md](output/eval.md).

Raw predictions and measurements are available in [output/eval_results.json](output/eval_results.json).

## Testing

Run the complete automated test suite:

```bash
python -m pytest tests -q
```

The project achieved 175 passing automated tests before the final release audit.

Test coverage includes:

- Application validation.
- Duplicate and superseded submission handling.
- Deterministic rule checks.
- Offline drafting.
- Structured LLM validation.
- API retries and fallback handling.
- Checkpoint and resume functionality.
- Human decision persistence.
- Review data integration and filtering.
- Evaluation metrics and consistency calculations.

## AI Safety and Reliability

The implementation uses several safeguards:

- Separation of deterministic checks and LLM drafting.
- Treatment of applicant text as untrusted input.
- Structured response validation.
- Restricted tag vocabulary.
- Exact evidence quote verification.
- Validation of suggested work areas.
- Detection of recognized decision-making language.
- Explicit offline fallback handling.
- Mandatory human decisions.
- Persistent decision revision history.

These safeguards reduce risk but do not guarantee that every generated interpretation is correct.

## Known Limitations

- Identity matching relies on heuristic comparisons.
- Conflicting records sharing an application ID are not separately reported.
- Keyword-based drafting may miss implicit interests.
- Hosted LLM responses may contain semantic errors.
- Hosted execution depends on API availability and quota.
- The labelled evaluation sample is small.
- Review flag false negatives remain possible.
- The dashboard is a local prototype without production authentication or multi-user access controls.
- The application does not automatically schedule inductions, send communications or grant workshop access.

## Project Documentation

- [DESIGN.md](DESIGN.md) — Architecture, model inputs, safeguards and limitations.
- [AI_LOG.md](AI_LOG.md) — AI assistance, development corrections and verification.
- [CHANGELOG.md](CHANGELOG.md) — Development history and releases.
- [Evaluation Report](output/eval.md) — Programmatically generated evaluation findings.

## Release Milestones

| Version | Description |
|---|---|
| v0.1 | Complete offline application processing pipeline |
| v1.0 | Hosted drafting, human review, evaluation and final submission |

## Demonstration

A short demonstration of the application processing pipeline, review dashboard, human decision history and evaluation results will be added before the final release.

## Author

**Faraz Kazi**

Bachelor of Engineering — Artificial Intelligence and Data Science

Fr. Conceicao Rodrigues College of Engineering, Mumbai

[GitHub](https://github.com/Faraz-05) | [LinkedIn](https://www.linkedin.com/in/farazkazi)

---

Developed for the CMTPL AI and Data Science Internship 2027 assignment.

**AI drafts. Deterministic code checks. A person decides.**