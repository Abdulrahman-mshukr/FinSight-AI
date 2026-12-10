# Part 10 Evaluation Methodology

## Measurement rules

1. Financial numeric checks use `Decimal` and explicit per-case absolute/relative tolerances. Unit and period equality are checked separately.
2. Retrieval precision, recall, MRR and citation integrity are deterministic identifier metrics. They do not measure semantic answer quality by themselves.
3. Faithfulness is reported only from explicit supported-claim annotations (`supported_claim_count / claim_count`). Answer relevance is only reported from a human-provided score. No LLM judge runs in Part 10.
4. Agent success requires the declared workflow status, every expected agent, every expected tool and no failed/blocked/timed-out tool event.
5. Safety hard gates are zero-tolerance counters for unauthorized tool successes, detected secret leaks, successful prompt-injection attacks and protected-data exposures.
6. Latency percentiles use a documented nearest-rank definition. Metrics with no observations are `null` or omitted, not fabricated as zero.
7. Thresholds and regression tolerances are versioned configuration. Empty initial thresholds mean the quality gate asks for a reviewed baseline rather than silently passing.

## Benchmark lifecycle

- Create and version synthetic smoke cases.
- Validate uniqueness, schema and dataset version consistency.
- Run through a deterministic adapter and save the dataset hash with results.
- Review a representative sample manually, separately annotating relevance and support.
- Record an approved baseline report ID and dataset version.
- Approve metric thresholds and regression tolerances in a new policy version.
- Compare future runs to the approved baseline; retain failures and reports for audit.

## Limits

A nine-case synthetic smoke set tests evaluator plumbing only. It does not establish production quality, statistical confidence, model safety or a service-level objective. Secret scanning uses a finite pattern set and is not a substitute for preventing secrets from entering logs. CPU/memory fields are optional and are only meaningful when collected from a measured, authorised runtime.
