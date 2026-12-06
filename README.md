
# Brasswork AI

A human-in-the-loop application review system developed
for the CMTPL AI and Data Science Internship 2027
take-home assignment.

## Overview

Brasswork AI helps makerspace staff review applications
through deterministic rule checks and AI-assisted drafting.

The system validates application data, identifies superseded
submissions, checks makerspace rules, and generates structured
review notes.

All final decisions remain with human staff.

## Core Principles

- AI drafts, a person decides.
- Business rules are evaluated by deterministic Python code.
- Original input files remain unchanged.
- AI-generated information must be grounded in application data.
- Staff decisions remain separate from AI-generated drafts.
- The pipeline must support offline execution.

## Technology Stack

- Python
- Pydantic
- OpenAI-compatible API
- Streamlit
- SQLite
- Scikit-learn
- Pytest

## Development Status

Currently under development.

## Assignment

CMTPL AI and Data Science Internship 2027.


## Getting Started

### Prerequisites

- Python 3.11 or later
- Git

### Installation

Clone the repository:

    git clone https://github.com/Faraz-05/Brasswork-AI.git
    cd Brasswork-AI

Create a virtual environment:

    python -m venv .venv

Activate on Windows CMD:

    .venv\Scripts\activate.bat

Activate on Linux/macOS:

    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt

### Run the Offline Pipeline

    python pipeline.py --input data --output output --offline

Offline mode requires no API key and makes no network calls.

### Generated Files

- rejected.csv: Unusable application records and reasons.
- superseded.csv: Earlier submissions replaced by newer ones.
- rule_checks.csv: Deterministic area-level rule findings.
- drafts.jsonl: Structured application review drafts.

### Run Tests

    python -m pytest tests -v

### Current Release

v0.1 implements the complete offline processing pipeline.

Hosted LLM drafting, staff review dashboard and evaluation
will be implemented in subsequent releases.

## Hosted LLM execution

Configure the following environment variables in `.env`:

- `LLM_BASE_URL`
- `LLM_MODEL`
- `LLM_API_KEY`
- `LLM_REQUEST_INTERVAL`
- `LLM_MAX_ATTEMPTS`

Run the hosted pipeline:

```bash
python pipeline.py --input data --output output
```

Resume an interrupted execution or retry previously unsuccessful drafts:

```bash
python pipeline.py --input data --output output --resume
```

Successful drafts generated using the configured model are reused during resumed execution. Progress is automatically checkpointed after each newly processed application.

Input fingerprints and model metadata are used to detect incompatible resume attempts. Outputs created before checkpoint support require unchanged input files and drafting logic when first imported.

The pipeline respects provider retry delays when available and uses bounded retries with offline fallback when hosted drafting fails.

Offline execution does not require API credentials or network connectivity.

```bash
python pipeline.py --input data --output output_offline --offline
```

## Human Review Dashboard

Launch the local staff review application:

```bash
python -m streamlit run app.py
```

The dashboard loads the original applications, deterministic rule results and generated drafts from the pipeline outputs.

### Features

- Search applications by ID or applicant name.
- Filter by requested area, tags, draft source and human review status.
- Inspect complete original application data.
- View deterministic rule results and supporting details.
- Inspect generated drafts, evidence and review flags.
- Record human decisions with reviewer names and reasons.
- View persistent decision history.
- Export the latest human decisions to `output/decisions.csv`.

### Human oversight

The generated drafts are advisory only. No application is automatically approved, declined or authorized by the AI.

Human decisions are stored independently in a local SQLite database at `output/review.db`. Every decision revision creates a new history record without modifying the original application or generated draft.

The dashboard does not require live LLM API access after pipeline outputs have been generated.

The reviewer name is self-reported. This application is a local review prototype and does not implement production authentication or role-based access control.

## Drafting Evaluation

The evaluation framework measures drafting performance against the supplied staff-labelled dataset.

Run the offline baseline:

```bash
python evaluate.py --input data --output output_offline --mode offline --runs 2
```

Run the hosted model evaluation and offline comparison:

```bash
python evaluate.py --input data --output output --mode both --runs 2
```

### Evaluation metrics

- Multi-label tag precision, recall and F1-score.
- Exact tag-set match.
- Review flag accuracy, precision, recall and F1-score.
- False-positive and false-negative analysis.
- Run-to-run prediction consistency.
- Mean, median and P95 drafting latency.
- Hosted API fallback rate.

### Generated evaluation files

| File | Description |
|---|---|
| `output/eval.md` | Automatically generated evaluation report |
| `output/eval_results.json` | Raw predictions, reference labels and calculated metrics |

Expected staff labels are excluded from model inputs to prevent evaluation data leakage.

Hosted pipeline metrics and successful LLM-only metrics are reported separately to distinguish model performance from offline fallback performance.

The evaluation measures advisory drafting quality, not automated applicant eligibility or final decisions.