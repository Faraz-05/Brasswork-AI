
# AI Usage Log

## AI Tools Used

### ChatGPT

ChatGPT was used as a development assistant throughout the project for:

- Planning the system architecture and implementation phases.
- Generating initial Python implementations and automated tests.
- Understanding application validation, deduplication and deterministic rule logic.
- Designing structured LLM prompts and response validation.
- Debugging API authentication, rate limits and checkpoint recovery.
- Developing the Streamlit review dashboard.
- Implementing evaluation metrics and report generation.
- Preparing technical documentation and Git workflows.

I reviewed the generated code, executed it locally, inspected terminal outputs, tested individual components and made corrections where necessary.

AI-generated suggestions were not treated as automatically correct. The following sections document issues identified during development and the changes made to address them.

## AI Corrections and Developer Changes

### Unavailable hosted model configuration

- **AI suggestion:** Initially configure `llama-3.3-70b-versatile` as the hosted model.
- **Issue:** The configured provider returned an HTTP 404 error because the model was unavailable.
- **Detection:** Executed a live API smoke test and inspected the provider error response.
- **Correction:** Retrieved the provider's available model list and selected `openai/gpt-oss-120b`.
- **Verification:** Successfully generated hosted application drafts and completed the labelled-sample evaluation.
- **Learning:** Model availability should be verified against the actual provider rather than relying on previously known model names.

### Calendar-based induction validity

- Considered approach: Representing 12 months as 365 days.
- Issue: Calendar years may include leap days.
- Detection: Compared the approach with the data dictionary,
  which specifies 12 months.
- Final implementation: Calculate the calendar anniversary
  of the induction completion date.
- Verification: Review expiry boundary tests.

### Rate-limit handling and resumable LLM execution

- **AI suggestion:** The initial hosted pipeline used two API attempts with a one-second initial retry delay.
- **Issue:** Full dataset execution encountered repeated HTTP 429 errors, resulting in excessive offline fallback drafts.
- **Detection:** Observed API error logs and compared the number of successful LLM drafts against the total application count.
- **Correction:** Introduced configurable request throttling, provider-aware retry delays, bounded retries, token usage tracking and resumable checkpoint-based execution.
- **Additional improvement:** Added input fingerprinting and model consistency checks to reduce the risk of reusing stale drafts.
- **Verification:** Checkpoint tests, offline pipeline execution and hosted resume execution.
- **Learning:** External API reliability requires integration testing, quota management and recovery mechanisms beyond mocked unit tests.

### Evaluation-driven discovery of model limitations

**Initial assumption:** The hosted LLM was expected to outperform the keyword-based offline baseline because of its ability to understand semantic context.

**How the issue was discovered:** I implemented a reproducible evaluation framework using 30 staff-labelled samples and executed two independent runs for each drafting mode.

**Observed results:**

- Offline tag F1-score: 92.86%.
- Hosted LLM tag F1-score: 91.33%.
- Offline review flag recall: 75.00%.
- Hosted LLM review flag recall: 62.50%.
- Hosted combined prediction consistency: 80.00%.
- Both approaches missed the required review flag for sample S30 in both runs.

**Action taken:** I retained the original measured results, documented the failure cases and reported precision, recall, F1-score, consistency and latency rather than relying only on accuracy.

**Learning:** A larger AI model does not necessarily outperform deterministic methods on every task. Structured output validation ensures output format and selected constraints but cannot guarantee semantic correctness. Human review remains essential, and evaluation results must be reported transparently.

### Hosted API reliability and resumable execution

**Initial issue:** The initial hosted pipeline experienced frequent HTTP 429 rate-limit errors. Although the automated tests passed, the real API workload produced many offline fallback drafts.

**How I noticed:** I inspected the terminal execution logs and counted the `drafted_by` values in the generated JSONL output.

**Changes made:** I introduced configurable request throttling, retry delays, provider error logging, checkpoint persistence and resumable execution. Successful hosted drafts were preserved instead of being regenerated.

**Observed results:**

- Initial hosted execution: 35 successful LLM drafts.
- First resumed execution: 176 successful LLM drafts.
- Final resumed execution: 204 successful LLM drafts out of 205 applications.
- The final resumed execution reused 176 drafts and attempted the remaining 29 applications.
- One application continued to receive HTTP 413 and was retained as an explicitly labelled offline fallback.

**Learning:** Mocked API tests are insufficient to establish real-world provider reliability. Resumable execution reduces unnecessary API calls, while explicit fallback handling prevents an individual model failure from interrupting the complete application review workflow.