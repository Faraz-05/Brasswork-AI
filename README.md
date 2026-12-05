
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