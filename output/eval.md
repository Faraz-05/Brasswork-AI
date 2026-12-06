# Brasswork AI — Drafting Evaluation

Generated at: 2026-12-06T16:25:39.223330+00:00

## Evaluation methodology

- Labelled samples: 30
- Repeated runs per mode: 2
- Reference labels were assigned by staff.
- Expected labels were excluded from model input.
- Tags are evaluated as unordered sets.
- Tag precision, recall and F1 are micro-averaged.
- Review flags are evaluated as binary predictions.
- Consistency measures unchanged tags and flags.
- Latency includes drafting, validation, retries and configured request waiting.
- Zero-denominator metrics are reported as zero.
- All final decisions remain the responsibility of human reviewers.

## Performance comparison

| Mode | Tag F1 | Exact tag match | Flag accuracy | Flag recall | Mean latency | Fallback rate |
|---|---:|---:|---:|---:|---:|---:|
| offline | 92.86% | 80.00% | 93.33% | 75.00% | 0.0006 s | 0.00% |
| hosted | 91.33% | 81.67% | 95.00% | 62.50% | 14.7741 s | 0.00% |

## Offline evaluation

- Model: Not applicable
- Unique samples: 30
- Total generations: 60

### Overall metrics

| Metric | Result |
|---|---:|
| Evaluated drafts | 60 |
| Tag precision | 92.86% |
| Tag recall | 92.86% |
| Tag F1-score | 92.86% |
| Exact tag match | 80.00% |
| Review flag accuracy | 93.33% |
| Review flag precision | 75.00% |
| Review flag recall | 75.00% |
| Review flag F1-score | 75.00% |
| Review false positives | 2 |
| Review false negatives | 2 |
| Mean latency | 0.0006 s |
| Median latency | 0.0005 s |
| P95 latency | 0.0009 s |
| Minimum latency | 0.0002 s |
| Maximum latency | 0.0030 s |
| Total drafting time | 0.0348 s |
| Offline fallback rate | 0.00% |

### Draft sources

- offline: 60

### Individual run results

| Run | Tag F1 | Exact match | Flag accuracy | Flag recall | Mean latency | Fallback rate |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 92.86% | 80.00% | 93.33% | 75.00% | 0.0007 s | 0.00% |
| 2 | 92.86% | 80.00% | 93.33% | 75.00% | 0.0005 s | 0.00% |

### Run-to-run consistency

| Metric | Result |
|---|---:|
| Tag consistency | 100.00% |
| Review flag consistency | 100.00% |
| Combined consistency | 100.00% |
| Samples with changed predictions | 0 |

**Changed sample IDs:** -


### Failure analysis

| Run | Sample | Missing tags | Extra tags | Expected flag | Predicted flag | Draft source |
|---|---|---|---|---|---|---|
| 1 | S12 | - | repair | False | False | offline |
| 1 | S24 | - | repair | False | False | offline |
| 1 | S25 | textiles | - | False | True | offline |
| 1 | S26 | - | software | False | False | offline |
| 1 | S28 | woodworking | - | True | True | offline |
| 1 | S30 | repair | - | True | False | offline |
| 2 | S12 | - | repair | False | False | offline |
| 2 | S24 | - | repair | False | False | offline |
| 2 | S25 | textiles | - | False | True | offline |
| 2 | S26 | - | software | False | False | offline |
| 2 | S28 | woodworking | - | True | True | offline |
| 2 | S30 | repair | - | True | False | offline |

Total prediction mismatches: 12

## Hosted evaluation

- Model: openai/gpt-oss-120b
- Unique samples: 30
- Total generations: 60

### Overall metrics

| Metric | Result |
|---|---:|
| Evaluated drafts | 60 |
| Tag precision | 88.76% |
| Tag recall | 94.05% |
| Tag F1-score | 91.33% |
| Exact tag match | 81.67% |
| Review flag accuracy | 95.00% |
| Review flag precision | 100.00% |
| Review flag recall | 62.50% |
| Review flag F1-score | 76.92% |
| Review false positives | 0 |
| Review false negatives | 3 |
| Mean latency | 14.7741 s |
| Median latency | 15.0480 s |
| P95 latency | 15.6828 s |
| Minimum latency | 1.9274 s |
| Maximum latency | 16.1769 s |
| Total drafting time | 886.4482 s |
| Offline fallback rate | 0.00% |

### Draft sources

- llm: 60

### Individual run results

| Run | Tag F1 | Exact match | Flag accuracy | Flag recall | Mean latency | Fallback rate |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 90.70% | 80.00% | 96.67% | 75.00% | 14.5367 s | 0.00% |
| 2 | 91.95% | 83.33% | 93.33% | 50.00% | 15.0116 s | 0.00% |

### Run-to-run consistency

| Metric | Result |
|---|---:|
| Tag consistency | 83.33% |
| Review flag consistency | 96.67% |
| Combined consistency | 80.00% |
| Samples with changed predictions | 6 |

**Changed sample IDs:** S04, S10, S15, S20, S26, S28

### Successful LLM drafts only

| Metric | Result |
|---|---:|
| Evaluated drafts | 60 |
| Tag precision | 88.76% |
| Tag recall | 94.05% |
| Tag F1-score | 91.33% |
| Exact tag match | 81.67% |
| Review flag accuracy | 95.00% |
| Review flag precision | 100.00% |
| Review flag recall | 62.50% |
| Review flag F1-score | 76.92% |
| Review false positives | 0 |
| Review false negatives | 3 |
| Mean latency | 14.7741 s |
| Median latency | 15.0480 s |
| P95 latency | 15.6828 s |
| Minimum latency | 1.9274 s |
| Maximum latency | 16.1769 s |
| Total drafting time | 886.4482 s |
| Offline fallback rate | 0.00% |

These metrics exclude offline fallback drafts and therefore represent only successful model generations.

### LLM-only consistency

Samples with successful LLM drafts in every run: 30

| Metric | Result |
|---|---:|
| Tag consistency | 83.33% |
| Review flag consistency | 96.67% |
| Combined consistency | 80.00% |
| Samples with changed predictions | 6 |

**Changed sample IDs:** S04, S10, S15, S20, S26, S28


### Failure analysis

| Run | Sample | Missing tags | Extra tags | Expected flag | Predicted flag | Draft source |
|---|---|---|---|---|---|---|
| 1 | S04 | repair | - | False | False | llm |
| 1 | S10 | - | software | False | False | llm |
| 1 | S12 | metalwork | repair | False | False | llm |
| 1 | S14 | - | electronics | False | False | llm |
| 1 | S19 | metalwork | electronics | False | False | llm |
| 1 | S26 | - | software | False | False | llm |
| 1 | S30 | - | - | True | False | llm |
| 2 | S12 | metalwork | repair | False | False | llm |
| 2 | S14 | - | electronics | False | False | llm |
| 2 | S15 | - | repair | False | False | llm |
| 2 | S19 | metalwork | electronics | False | False | llm |
| 2 | S20 | - | electronics | False | False | llm |
| 2 | S28 | - | - | True | False | llm |
| 2 | S30 | - | - | True | False | llm |

Total prediction mismatches: 14

## Hosted API usage

- Total Api Requests: 60
- Total Api Tokens: 65162
- Rate Limit Errors: 0

## Limitations

- The labelled sample is small and may not represent all real-world applications.
- Staff labels are reference annotations, not independently verified universal ground truth.
- Samples contain short application text rather than complete applicant and availability data.
- Deterministic eligibility checks are not evaluated by this drafting benchmark.
- Hosted pipeline metrics include fallback drafts; successful LLM metrics are shown separately.
- LLM-only metrics may be affected by selection bias because failed generations are excluded.
- Consistency measures tags and review flags, not identical generated prose.
- Latency depends on provider availability, hardware, network conditions and throttling.
- A review flag is not an approval or rejection.
