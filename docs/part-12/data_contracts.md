# Part 12 — Data Contracts

| Contract | Purpose | Key provenance requirements |
|---|---|---|
| `ResearchRequest` | Typed research request | Concrete subject/company; comparative requests carry at least two explicit company IDs; optional period/currency and locale |
| `ResearchScopePolicy` | Runtime allowlist | Empty-by-default company/source IDs; synthetic test data disabled by default |
| `EvidenceReference` | Retrieved RAG evidence | Source/company ID, document ID/title, page, SHA256, quoted span, score, synthetic flag |
| `EvidenceBundle` | Evidence set for one query | Unique evidence IDs and explicit excluded-injection IDs |
| `CalculationReference` | Existing deterministic calculation provenance | Engine/method, result SHA256, input fact IDs, period/currency/unit |
| `FinancialFact` | Exact financial fact | Exact Decimal value, optional company ID, period/unit/currency, evidence ID or calculation ID |
| `FinancialFactPack` | Facts and calculations for a report | Unique fact/calculation IDs and validated relationships |
| `ReportClaim` | One explicit claim in a draft | Claim type, evidence/calculation refs, assumption basis when applicable |
| `ValidatedClaim` | Claim check outcome | `supported`, `unsupported` or `review_required`, with deterministic reasons |
| `ReportSection` | Localised narrative section | Caller-supplied title/body and claim IDs; unlinked non-empty narrative forces partial status |
| `ReportArtifact` | Immutable-style report result contract | Request, status, facts, claims, citations, limitations, warnings, LLMOps refs |

## Numeric policy

Binary floats and booleans are rejected for `FinancialFact.value`. Numeric values must arrive as `Decimal`, integer or decimal string. Unit, currency and reporting period are retained. No conversion or recalculation occurs in Part 12.

## Claim policy

- `disclosed_fact`, `interpretation` and `forecast`: require evidence references.
- `calculated_result`: requires a known calculation reference.
- `assumption`: requires a textual assumption basis.
- Any unknown evidence/calculation ID fails validation.
- A non-material unsupported claim is marked `review_required`; a material unsupported claim is marked `unsupported`.

The validator checks reference integrity, not semantic entailment.
