# Brasswork AI — System Design

**Design principle: AI drafts, a person decides.**

## 1. System Architecture

Brasswork AI is a human-in-the-loop application review system for Brasswork Makerspace. It separates deterministic rule checking, AI-assisted drafting and human decision-making.

```text
Application JSONL + Area Rules
              |
     Validation and Deduplication
              |
     Deterministic Rule Engine
              |
     Hosted LLM / Offline Drafting
              |
     Structured Draft Validation
              |
      Streamlit Review Dashboard
              |
     Human Decision + Audit History
              |
         decisions.csv
```

The Python pipeline validates each application independently and records unusable records in `rejected.csv`. Applications are matched using normalized names, dates of birth and contact information to retain the latest submission. Earlier identified submissions are recorded in `superseded.csv`.

The rule engine checks area availability, age requirements, guardian requirements, induction validity and scheduling compatibility using the supplied area configuration. These checks are performed by Python, not the language model.

Drafts are generated through an OpenAI-compatible API. The hosted model used is `openai/gpt-oss-120b` through Groq. Offline mode uses deterministic keyword extraction and rule-based summaries without requiring network access or credentials.

Request throttling, retries, checkpointing and resumable execution improve reliability. Unsuccessful model generations produce explicitly labelled offline fallback drafts.

## 2. Model Inputs and Safeguards

The model receives:

- Applicant experience and project idea.
- Requested work areas.
- Deterministic rule-check results.
- Available work areas and their names.
- Instructions defining the allowed output structure.

Experience and project descriptions provide the context needed to identify relevant tags, summarize interests, suggest areas and formulate questions for staff. Rule results provide factual context without allowing the model to determine eligibility.

Structured personal information such as applicant names, email addresses, phone numbers, dates of birth and emergency contacts is excluded from the model payload. However, free-text descriptions may contain personal information entered by applicants.

Rule-check details may contain applicant-specific information derived from the original submission.

Applicant text is treated as untrusted input. The system prompt instructs the model not to follow embedded instructions, override rules or make applicant decisions.

Pydantic validation checks the draft structure, allowed tags and required fields. Additional validation verifies that evidence quotes occur in the original text, suggested areas are open and generated prose does not contain recognized decision-making language.

Invalid model responses are retried or replaced with an offline fallback. These safeguards reduce risk but cannot guarantee complete semantic correctness or prevent every prompt injection.

## 3. Human Responsibility

The Streamlit dashboard allows staff to filter applications and inspect the original submission, deterministic rule results and clearly labelled AI-generated drafts.

Every application requires a human decision, even when `needs_review` is false. This flag indicates additional attention rather than approval or rejection.

Staff independently choose whether to book an induction, ask for more information or decline an application. Decisions are stored separately from AI drafts in SQLite, with reviewer information, timestamps, reasons and revision history.

The system exports the latest recorded human decision for each reviewed application to `decisions.csv`. AI-generated drafts cannot directly create or modify human decisions.

## 4. Evaluation and Limitations

The evaluation framework compares offline and hosted drafting against 30 staff-labelled samples across two runs per mode. It calculates tag precision, recall, F1-score, exact match, review flag metrics, consistency, latency and failure cases.

The measured offline and hosted tag F1-scores were 92.86% and 91.33%, respectively. Hosted review flag accuracy was 95%, but review flag recall was only 62.50%. Both approaches missed some cases requiring additional attention.

These results demonstrate that valid structured output does not guarantee correct interpretation. Detailed measurements are available in `output/eval.md`.

Known limitations include:

- Identity matching is heuristic and may miss name changes, inconsistent contact details or ambiguous identities.
- Keyword-based drafting may miss implicit interests.
- LLM drafts may contain semantic errors despite passing validation.
- Hosted execution depends on provider availability and rate limits.
- The labelled sample is small and does not represent every possible application.
- The system does not automatically book induction sessions, send communications or grant workshop access.
- The review application is a local prototype, not a production multi-user system with authentication and role-based access control.
- Repeated application IDs are collapsed into one record. The supplied dataset contains one verified identical duplicate. Conflicting records sharing the same application ID are not separately reported.

Final responsibility for interpreting application information, resolving uncertainty and making decisions remains with human staff.