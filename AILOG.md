
# AI Usage Log

## AI Tools Used

### ChatGPT

## AI Corrections and Developer Changes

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
